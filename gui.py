# pip install customtkinter pillow ultralytics
# Run: python gui.py

import os
import csv
import json
import threading
import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image
from ultralytics import YOLO

# ==========================================
# SETTINGS
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATHS = [
    os.path.join(BASE_DIR, "runs", "detect", "plant_disease_quick", "weights", "best.pt"),
    os.path.join(BASE_DIR, "runs", "detect", "runs", "plant_disease_quick", "weights", "best.pt"),
    os.path.join(BASE_DIR, "runs", "detect", "runs", "plant_disease_train", "weights", "best.pt"),
    os.path.join(BASE_DIR, "best.pt"),
]

# All scan results are saved here so history survives app restarts
HISTORY_FILE = os.path.join(BASE_DIR, "detection_history.json")

IMG_SIZE = 320      # use the same imgsz you trained with
CONF = 0.10         # confidence threshold
DEVICE = "cpu"      # use 0 if you have a GPU

# Colors
C_DARK = "#0F1623"
C_SIDEBAR = "#111A29"
C_LIGHT_BG = "#F1F8F5"
C_CARD = "#151E2D"
C_CARD_2 = "#1D2839"
C_GREEN = "#16A34A"
C_GREEN_H = "#15803D"
C_BLUE = "#4F46E5"
C_BLUE_H = "#4338CA"
C_TEXT_MUTED = "#94A3B8"
C_ORANGE = "#F59E0B"
C_RED = "#EF4444"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

FONT = "Segoe UI"


# ==========================================
# DISEASE KNOWLEDGE BASE (keyword based)
# Edit/add entries here to match your own classes
# ==========================================
DISEASE_DB = [
    ("healthy", {
        "description": "The plant looks healthy. No visible disease symptoms were detected on the leaf.",
        "treatment": ["No treatment needed", "Continue regular monitoring"],
        "prevention": ["Maintain proper irrigation", "Keep field clean of weeds", "Inspect leaves weekly"],
        "local": ["Compost or farmyard manure improves plant immunity"],
        "cost": ["Preventive care costs far less than treatment"],
    }),
    ("blight", {
        "description": "Blight is a fungal/bacterial disease that causes dark brown lesions, often with rings, "
                       "leading to yellowing, wilting and leaf drop.",
        "treatment": ["Apply a copper-based fungicide (follow label dose)",
                      "Remove affected leaves and destroy them",
                      "Avoid overhead watering"],
        "prevention": ["Crop rotation every season", "Use disease-free seed", "Improve air circulation"],
        "local": ["Neem oil spray (5 ml per litre of water)", "Buttermilk spray as mild antifungal"],
        "cost": ["Neem oil is cheaper than chemical fungicides", "Remove infected leaves early to save cost"],
    }),
    ("rust", {
        "description": "Rust is a fungal disease showing orange to reddish pustules or spots on leaves, "
                       "which reduce photosynthesis and yield.",
        "treatment": ["Apply a recommended fungicide (sulfur or triazole based)",
                      "Remove heavily infected leaves",
                      "Avoid wetting the foliage"],
        "prevention": ["Plant resistant varieties", "Keep proper plant spacing", "Remove fallen leaves"],
        "local": ["Neem oil spray", "Baking soda solution (1 tsp per litre) as mild spray"],
        "cost": ["Early removal of leaves is free and effective"],
    }),
    ("mildew", {
        "description": "Mildew appears as white or grey powdery growth on leaves, thriving in humid conditions.",
        "treatment": ["Spray sulfur-based fungicide", "Remove severely affected leaves", "Reduce humidity"],
        "prevention": ["Improve airflow", "Avoid excess nitrogen", "Water at the base of plant"],
        "local": ["Diluted milk spray (1:9 with water)", "Neem oil spray"],
        "cost": ["Milk spray is a very low-cost option"],
    }),
    ("spot", {
        "description": "Leaf spot is a fungal or bacterial disease causing circular dark spots that can merge "
                       "and cause leaf drop.",
        "treatment": ["Remove affected leaves", "Apply copper-based fungicide (follow label)", "Keep leaves dry"],
        "prevention": ["Avoid overcrowding", "Use drip irrigation", "Rotate crops"],
        "local": ["Neem oil spray", "Garlic extract spray"],
        "cost": ["Sanitation (removing leaves) costs nothing"],
    }),
    ("scab", {
        "description": "Scab is a fungal disease producing rough, dark, scabby lesions on leaves and fruit.",
        "treatment": ["Apply fungicide as per local guidance", "Remove infected leaves and fruit"],
        "prevention": ["Clean up fallen leaves", "Prune for airflow", "Use resistant varieties"],
        "local": ["Neem oil spray"],
        "cost": ["Pruning and cleanup reduce chemical need"],
    }),
    ("rot", {
        "description": "Rot is caused by fungi or bacteria and leads to soft, dark, decaying tissue.",
        "treatment": ["Remove and destroy rotten parts", "Apply recommended fungicide", "Improve drainage"],
        "prevention": ["Avoid waterlogging", "Handle plants gently", "Rotate crops"],
        "local": ["Wood ash around base can reduce moisture"],
        "cost": ["Better drainage is a one-time low-cost fix"],
    }),
    ("virus", {
        "description": "Viral diseases cause mosaic patterns, curling, stunting and yellowing. They spread via insects.",
        "treatment": ["Remove and safely destroy infected plants", "Control insects (aphids, whiteflies)"],
        "prevention": ["Use virus-free seedlings", "Install yellow sticky traps", "Control weeds"],
        "local": ["Neem oil spray to repel insect vectors"],
        "cost": ["Sticky traps are cheap and effective"],
    }),
    ("mosaic", {
        "description": "Mosaic virus causes light and dark green mottling on leaves and stunted growth.",
        "treatment": ["Remove infected plants", "Control insect vectors"],
        "prevention": ["Use certified seed", "Disinfect tools", "Control weeds"],
        "local": ["Neem oil spray"],
        "cost": ["Early removal prevents field-wide loss"],
    }),
    ("curl", {
        "description": "Leaf curl is usually viral and spread by whiteflies, causing curled, thickened leaves.",
        "treatment": ["Remove infected plants", "Control whiteflies"],
        "prevention": ["Use resistant varieties", "Yellow sticky traps", "Reflective mulch"],
        "local": ["Neem oil spray"],
        "cost": ["Sticky traps are low cost"],
    }),
    ("mite", {
        "description": "Spider mites suck plant sap, leaving tiny yellow speckles and fine webbing.",
        "treatment": ["Spray miticide or insecticidal soap", "Wash leaves with water spray"],
        "prevention": ["Avoid dusty, dry conditions", "Encourage natural predators"],
        "local": ["Neem oil or soap-water spray"],
        "cost": ["Soap-water spray costs almost nothing"],
    }),
    ("mold", {
        "description": "Mold appears as fuzzy grey/olive growth on leaves, common in humid conditions.",
        "treatment": ["Remove affected leaves", "Improve ventilation", "Apply suitable fungicide"],
        "prevention": ["Reduce humidity", "Avoid overhead watering"],
        "local": ["Neem oil spray"],
        "cost": ["Ventilation improvements are low cost"],
    }),
]

DEFAULT_INFO = {
    "description": "A possible plant disease was detected. Please confirm with a local agriculture expert.",
    "treatment": ["Inspect affected leaves carefully", "Remove severely damaged plant parts",
                  "Consult an agriculture expert for exact treatment"],
    "prevention": ["Maintain proper watering", "Keep field clean", "Rotate crops"],
    "local": ["Neem oil spray is a safe general option"],
    "cost": ["Early detection reduces treatment cost"],
}


def get_info(name):
    n = name.lower()
    for key, info in DISEASE_DB:
        if key in n:
            return info
    return DEFAULT_INFO


def pretty_name(name):
    return name.replace("___", " - ").replace("__", " ").replace("_", " ").strip().title()


def severity_from(area_ratio):
    """Estimate severity from infected area (box coverage)."""
    if area_ratio < 0.08:
        return "Low", C_GREEN
    if area_ratio < 0.30:
        return "Moderate", C_ORANGE
    return "High", C_RED


# ==========================================
# APP
# ==========================================
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Agriculture Shield Ai | Crop Disease Detection")
        self.geometry("1400x860")
        self.minsize(1180, 740)
        self.configure(fg_color=C_DARK)

        self.model = None
        self.image_paths = []        # currently selected images (can be many)
        self.current_index = 0       # which selected image is on screen
        self.batch_results = {}      # path -> (annotated PIL image, detections)
        self.history = self._load_history()   # newest first, saved on disk
        self.hist_rows = []
        self.nav_buttons = {}
        self.pages = {}
        self.tab_frames = {}

        self._build_header()
        self._build_body()
        self.show_page("detect")

        # Show previously saved history (newest on top)
        for rec in reversed(self.history):
            self._add_history_row(rec)

        threading.Thread(target=self._load_model, daemon=True).start()

    # ---------------- history storage ----------------
    def _load_history(self):
        try:
            with open(HISTORY_FILE, encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save_history(self):
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print("Could not save history:", e)

    # ---------------- model ----------------
    def _load_model(self):
        path = next((p for p in MODEL_PATHS if os.path.exists(p)), None)
        if path is None:
            self.after(0, lambda: self._set_status("Model not found", C_RED))
            self.after(0, lambda: messagebox.showerror(
                "Model not found", "best.pt was not found. Please check MODEL_PATHS."))
            return
        try:
            self.model = YOLO(path)
            n = len(self.model.names)
            self.after(0, lambda: self._set_status("AI-Powered", C_GREEN))
            self.after(0, lambda: self.model_info.configure(
                text=f"YOLO model\n{n} disease classes\nImage size: {IMG_SIZE}"))
        except Exception as e:
            self.after(0, lambda: self._set_status("Model error", C_RED))
            self.after(0, lambda: messagebox.showerror("Model error", str(e)))

    def _set_status(self, text, color):
        self.status_pill.configure(text=f"●  {text}", text_color=color)

    # ---------------- header ----------------
    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color=C_DARK, height=76, corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)

        logo = ctk.CTkLabel(header, text="🌱", font=(FONT, 26), width=52, height=52,
                            fg_color=C_GREEN, corner_radius=14)
        logo.pack(side="left", padx=(26, 12), pady=12)

        titles = ctk.CTkFrame(header, fg_color="transparent")
        titles.pack(side="left")
        ctk.CTkLabel(titles, text="Agriculture Shield AI", font=(FONT, 22, "bold"),
                     text_color="#22C55E").pack(anchor="w")
        ctk.CTkLabel(titles, text="Smart Agriculture Companion", font=(FONT, 12),
                     text_color=C_TEXT_MUTED).pack(anchor="w")

        self.status_pill = ctk.CTkLabel(
            header, text="●  Loading model...", font=(FONT, 12, "bold"),
            text_color=C_ORANGE, fg_color="#18263A", corner_radius=14, height=30, padx=14)
        self.status_pill.pack(side="left", padx=24)

    # ---------------- body ----------------
    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)

        # sidebar
        sidebar = ctk.CTkFrame(body, fg_color=C_SIDEBAR, width=270, corner_radius=0)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        nav = [("home", "⌂   Home"), ("detect", "◉   Crop Disease"),
               ("history", "▤   Detection History")]
        for key, text in nav:
            b = ctk.CTkButton(sidebar, text=text, anchor="w", height=50, corner_radius=12,
                              font=(FONT, 15, "bold"), fg_color="transparent",
                              hover_color="#1C2A3F", text_color="#E2E8F0",
                              command=lambda k=key: self.show_page(k))
            b.pack(fill="x", padx=18, pady=(20 if key == "home" else 4, 4))
            self.nav_buttons[key] = b

        ctk.CTkButton(sidebar, text="⇩   Export CSV", anchor="w", height=50, corner_radius=12,
                      font=(FONT, 15, "bold"), fg_color="transparent", hover_color="#1C2A3F",
                      text_color="#E2E8F0", command=self.export_csv).pack(fill="x", padx=18, pady=4)
        ctk.CTkButton(sidebar, text="✕   Clear History", anchor="w", height=50, corner_radius=12,
                      font=(FONT, 15, "bold"), fg_color="transparent", hover_color="#1C2A3F",
                      text_color="#E2E8F0", command=self.clear_history).pack(fill="x", padx=18, pady=4)

        info = ctk.CTkFrame(sidebar, fg_color="#2563EB", corner_radius=16)
        info.pack(side="bottom", fill="x", padx=18, pady=22)
        ctk.CTkLabel(info, text="⚡  Model Information", font=(FONT, 14, "bold"),
                     text_color="white").pack(anchor="w", padx=16, pady=(14, 4))
        self.model_info = ctk.CTkLabel(info, text="Loading...", font=(FONT, 12),
                                       text_color="#DBEAFE", justify="left")
        self.model_info.pack(anchor="w", padx=16, pady=(0, 14))

        # main area
        self.main = ctk.CTkFrame(body, fg_color=C_LIGHT_BG, corner_radius=0)
        self.main.pack(side="left", fill="both", expand=True)

        self._build_detect_page()
        self._build_history_page()
        self._build_home_page()

    def show_page(self, key):
        for k, page in self.pages.items():
            page.pack_forget()
        self.pages[key].pack(fill="both", expand=True)
        for k, b in self.nav_buttons.items():
            b.configure(fg_color=C_GREEN if k == key else "transparent")

    # ---------------- home ----------------
    def _build_home_page(self):
        page = ctk.CTkFrame(self.main, fg_color=C_LIGHT_BG)
        self.pages["home"] = page
        ctk.CTkLabel(page, text="Welcome to Agriculture Shield AI", font=(FONT, 34, "bold"),
                     text_color="#15803D").pack(pady=(120, 10))
        ctk.CTkLabel(page, text="Detect crop diseases instantly from leaf photos.",
                     font=(FONT, 16), text_color="#64748B").pack()
        ctk.CTkButton(page, text="Start Disease Detection", height=52, width=260, corner_radius=14,
                      font=(FONT, 16, "bold"), fg_color=C_GREEN, hover_color=C_GREEN_H,
                      command=lambda: self.show_page("detect")).pack(pady=30)

    # ---------------- detect page ----------------
    def _build_detect_page(self):
        page = ctk.CTkScrollableFrame(self.main, fg_color=C_LIGHT_BG, corner_radius=0)
        self.pages["detect"] = page

        title_row = ctk.CTkFrame(page, fg_color="transparent")
        title_row.pack(pady=(14, 0))
        ctk.CTkLabel(title_row, text="📷", font=(FONT, 24), width=56, height=56,
                     fg_color=C_GREEN, corner_radius=14, text_color="white").pack(side="left", padx=12)
        ctk.CTkLabel(title_row, text="AI Crop Disease Detection", font=(FONT, 34, "bold"),
                     text_color="#16A34A").pack(side="left")
        ctk.CTkLabel(page, text="Upload one or many photos of your crop for instant AI-powered disease "
                                "identification with personalized treatment recommendations",
                     font=(FONT, 15), text_color="#94A3B8").pack(pady=(6, 18))

        cols = ctk.CTkFrame(page, fg_color="transparent")
        cols.pack(fill="both", expand=True, padx=24)
        cols.columnconfigure(0, weight=1, uniform="c")
        cols.columnconfigure(1, weight=1, uniform="c")

        # LEFT
        left = ctk.CTkFrame(cols, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        drop = ctk.CTkFrame(left, fg_color="#C8DDD2", corner_radius=20,
                            border_width=2, border_color="#22C55E")
        drop.pack(fill="x")
        self.preview = ctk.CTkLabel(
            drop, text="🌿\n\nClick to choose leaf images\n(you can select multiple)\nJPG / PNG / BMP",
            font=(FONT, 16, "bold"), text_color="#15803D", height=380, cursor="hand2")
        self.preview.pack(fill="x", padx=16, pady=(16, 4))
        self.preview.bind("<Button-1>", lambda e: self.choose_images())
        self.file_label = ctk.CTkLabel(drop, text="No image selected", font=(FONT, 12),
                                       text_color="#64748B")
        self.file_label.pack(pady=(0, 6))

        # Navigation between selected images
        nav_row = ctk.CTkFrame(drop, fg_color="transparent")
        nav_row.pack(pady=(0, 14))
        self.prev_btn = ctk.CTkButton(nav_row, text="◀", width=44, height=34, corner_radius=10,
                                      fg_color=C_GREEN, hover_color=C_GREEN_H, state="disabled",
                                      command=lambda: self.step_image(-1))
        self.prev_btn.pack(side="left", padx=8)
        self.nav_lbl = ctk.CTkLabel(nav_row, text="0 / 0", font=(FONT, 13, "bold"),
                                    text_color="#15803D", width=80)
        self.nav_lbl.pack(side="left")
        self.next_btn = ctk.CTkButton(nav_row, text="▶", width=44, height=34, corner_radius=10,
                                      fg_color=C_GREEN, hover_color=C_GREEN_H, state="disabled",
                                      command=lambda: self.step_image(1))
        self.next_btn.pack(side="left", padx=8)

        btns = ctk.CTkFrame(left, fg_color="transparent")
        btns.pack(fill="x", pady=16)
        btns.columnconfigure((0, 1), weight=1, uniform="b")
        ctk.CTkButton(btns, text="📷  Choose Images", height=56, corner_radius=14,
                      font=(FONT, 16, "bold"), fg_color=C_GREEN, hover_color=C_GREEN_H,
                      command=self.choose_images).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.analyze_btn = ctk.CTkButton(btns, text="⚡  Analyze with AI", height=56, corner_radius=14,
                                         font=(FONT, 16, "bold"), fg_color=C_BLUE,
                                         hover_color=C_BLUE_H, command=self.analyze)
        self.analyze_btn.grid(row=0, column=1, sticky="ew", padx=(8, 0))

        tips = ctk.CTkFrame(left, fg_color="#DCE6F7", corner_radius=16,
                            border_width=1, border_color="#A5B4FC")
        tips.pack(fill="x")
        ctk.CTkLabel(tips, text="💡  Photography Tips for Best Results", font=(FONT, 15, "bold"),
                     text_color="#4338CA").pack(anchor="w", padx=18, pady=(14, 4))
        ctk.CTkLabel(tips, text="•  Use natural daylight, avoid shadows\n•  Keep the leaf in focus and close\n"
                                "•  Capture the affected area clearly\n•  Use a plain background if possible",
                     font=(FONT, 13), text_color="#475569", justify="left").pack(anchor="w", padx=18, pady=(0, 14))

        # RIGHT
        card = ctk.CTkFrame(cols, fg_color=C_CARD, corner_radius=22)
        card.grid(row=0, column=1, sticky="nsew", padx=(12, 0))

        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=26, pady=(26, 8))
        self.icon_lbl = ctk.CTkLabel(head, text="!", width=46, height=46, corner_radius=23,
                                     font=(FONT, 22, "bold"), fg_color="transparent",
                                     text_color="#64748B", bg_color="transparent")
        self.icon_lbl.pack(side="left", padx=(0, 14))
        t = ctk.CTkFrame(head, fg_color="transparent")
        t.pack(side="left", fill="x", expand=True)
        self.disease_lbl = ctk.CTkLabel(t, text="Waiting for scan...", font=(FONT, 26, "bold"),
                                        text_color="white", anchor="w", justify="left", wraplength=420)
        self.disease_lbl.pack(anchor="w")
        self.sub_lbl = ctk.CTkLabel(t, text="Upload images and click Analyze",
                                    font=(FONT, 15), text_color=C_TEXT_MUTED)
        self.sub_lbl.pack(anchor="w")

        metrics = ctk.CTkFrame(card, fg_color="transparent")
        metrics.pack(fill="x", padx=26, pady=(10, 6))
        metrics.columnconfigure(0, weight=1)
        left_m = ctk.CTkFrame(metrics, fg_color="transparent")
        left_m.grid(row=0, column=0, sticky="ew", padx=(0, 20))
        row = ctk.CTkFrame(left_m, fg_color="transparent")
        row.pack(fill="x")
        ctk.CTkLabel(row, text="Confidence", font=(FONT, 14), text_color=C_TEXT_MUTED).pack(side="left")
        self.conf_lbl = ctk.CTkLabel(row, text="-- %", font=(FONT, 14, "bold"), text_color="white")
        self.conf_lbl.pack(side="right")
        self.conf_bar = ctk.CTkProgressBar(left_m, height=12, corner_radius=6,
                                           progress_color="#22C55E", fg_color="#2B3648")
        self.conf_bar.set(0)
        self.conf_bar.pack(fill="x", pady=(8, 0))

        sev = ctk.CTkFrame(metrics, fg_color="transparent")
        sev.grid(row=0, column=1)
        ctk.CTkLabel(sev, text="Severity", font=(FONT, 14), text_color=C_TEXT_MUTED).pack(anchor="w")
        self.sev_lbl = ctk.CTkLabel(sev, text="--", font=(FONT, 14, "bold"), corner_radius=10,
                                    fg_color="#2B3648", text_color="white", padx=14, height=30)
        self.sev_lbl.pack(anchor="w", pady=(4, 0))

        desc = ctk.CTkFrame(card, fg_color=C_CARD_2, corner_radius=14)
        desc.pack(fill="x", padx=26, pady=14)
        ctk.CTkLabel(desc, text="ⓘ  Description", font=(FONT, 16, "bold"),
                     text_color="white").pack(anchor="w", padx=18, pady=(14, 4))
        self.desc_lbl = ctk.CTkLabel(desc, text="Disease details will appear here after analysis.",
                                     font=(FONT, 14), text_color="#CBD5E1", justify="left",
                                     wraplength=520, anchor="w")
        self.desc_lbl.pack(anchor="w", padx=18, pady=(0, 16))

        self.tabs = ctk.CTkTabview(card, fg_color="transparent", height=300,
                                   segmented_button_selected_color=C_GREEN,
                                   segmented_button_selected_hover_color=C_GREEN_H,
                                   segmented_button_unselected_color=C_CARD_2)
        self.tabs.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        for name, key in [("Treatment", "treatment"), ("Prevention", "prevention"),
                          ("Local Remedies", "local"), ("Cost-Effective", "cost")]:
            tab = self.tabs.add(name)
            sf = ctk.CTkScrollableFrame(tab, fg_color="transparent", height=230)
            sf.pack(fill="both", expand=True)
            self.tab_frames[key] = sf
            self._fill_tab(key, ["Results will appear after analysis."], numbered=False)

    def _fill_tab(self, key, items, numbered=True):
        frame = self.tab_frames[key]
        for w in frame.winfo_children():
            w.destroy()
        for i, text in enumerate(items, 1):
            row = ctk.CTkFrame(frame, fg_color=C_CARD_2, corner_radius=12)
            row.pack(fill="x", pady=5)
            if numbered:
                ctk.CTkLabel(row, text=str(i), width=28, height=28, corner_radius=14,
                             fg_color=C_GREEN, text_color="white",
                             font=(FONT, 12, "bold")).pack(side="left", padx=(12, 10), pady=12)
            ctk.CTkLabel(row, text=text, font=(FONT, 14), text_color="#E2E8F0",
                         wraplength=430, justify="left", anchor="w").pack(
                side="left", fill="x", expand=True, padx=(12 if not numbered else 0, 12), pady=10)

    # ---------------- history page ----------------
    def _build_history_page(self):
        page = ctk.CTkFrame(self.main, fg_color=C_LIGHT_BG, corner_radius=0)
        self.pages["history"] = page
        ctk.CTkLabel(page, text="Detection History", font=(FONT, 30, "bold"),
                     text_color="#15803D").pack(pady=(24, 4))
        self.hist_count = ctk.CTkLabel(page, text=f"{len(self.history)} images scanned",
                                       font=(FONT, 14), text_color="#64748B")
        self.hist_count.pack(pady=(0, 14))
        self.hist_list = ctk.CTkScrollableFrame(page, fg_color="transparent")
        self.hist_list.pack(fill="both", expand=True, padx=40, pady=(0, 24))

    def _add_history_row(self, rec):
        """Adds a row at the TOP of the history list (newest first)."""
        row = ctk.CTkFrame(self.hist_list, fg_color=C_CARD, corner_radius=14)
        if self.hist_rows:
            row.pack(fill="x", pady=5, before=self.hist_rows[0])
        else:
            row.pack(fill="x", pady=5)
        self.hist_rows.insert(0, row)

        color = C_RED if rec["status"] == "Disease Detected" else C_GREEN
        ctk.CTkLabel(row, text="●", text_color=color, font=(FONT, 18)).pack(side="left", padx=(18, 8), pady=16)
        ctk.CTkLabel(row, text=rec["image"], font=(FONT, 14, "bold"), text_color="white",
                     width=220, anchor="w").pack(side="left")
        ctk.CTkLabel(row, text=rec["disease"], font=(FONT, 14), text_color="#CBD5E1",
                     width=260, anchor="w").pack(side="left")
        ctk.CTkLabel(row, text=f'{rec["confidence"]:.1f}%', font=(FONT, 14, "bold"),
                     text_color="#22C55E", width=80).pack(side="left")
        ctk.CTkButton(row, text="View", width=64, height=30, corner_radius=8,
                      fg_color=C_BLUE, hover_color=C_BLUE_H,
                      command=lambda r=rec: self._open_from_history(r)).pack(side="right", padx=(6, 16))
        ctk.CTkLabel(row, text=rec["time"], font=(FONT, 12), text_color=C_TEXT_MUTED).pack(side="right", padx=8)
        self.hist_count.configure(text=f"{len(self.history)} images scanned")

    def _open_from_history(self, rec):
        path = rec.get("path")
        if not path or not os.path.exists(path):
            messagebox.showwarning("File missing", "The original image file could not be found.")
            return
        self.image_paths = [path]
        self.batch_results = {}
        self.current_index = 0
        self._show_current()
        self.show_page("detect")

    # ---------------- image selection / preview ----------------
    def _fit(self, img, max_w=620, max_h=380):
        w, h = img.size
        r = min(max_w / w, max_h / h)
        return (max(1, int(w * r)), max(1, int(h * r)))

    def _show_preview(self, pil_img):
        # Full-resolution image + CTkImage = sharp on high-DPI screens
        size = self._fit(pil_img)
        ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=size)
        self.preview.configure(image=ctk_img, text="")
        self.preview.image = ctk_img

    def choose_images(self):
        paths = filedialog.askopenfilenames(
            title="Select Crop Leaf Images (multiple allowed)",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.bmp *.webp")])
        if not paths:
            return
        self.image_paths = list(paths)
        self.batch_results = {}
        self.current_index = 0
        self._show_current()

    def step_image(self, delta):
        if not self.image_paths:
            return
        self.current_index = (self.current_index + delta) % len(self.image_paths)
        self._show_current()

    def _show_current(self):
        """Shows the selected image at current_index (with its result if analyzed)."""
        if not self.image_paths:
            return
        path = self.image_paths[self.current_index]
        n = len(self.image_paths)
        self.nav_lbl.configure(text=f"{self.current_index + 1} / {n}")
        self.file_label.configure(text=os.path.basename(path))
        state = "normal" if n > 1 else "disabled"
        self.prev_btn.configure(state=state)
        self.next_btn.configure(state=state)

        if path in self.batch_results:
            annotated, dets = self.batch_results[path]
            self._show_preview(annotated)
            self._render_result(dets)
        else:
            self._show_preview(Image.open(path).convert("RGB"))
            self._reset_result()

    # ---------------- result panel ----------------
    def _reset_result(self):
        self.disease_lbl.configure(text="Waiting for scan...")
        self.sub_lbl.configure(text="Click Analyze with AI")
        self.icon_lbl.configure(text="!", text_color="#64748B")
        self.conf_lbl.configure(text="-- %")
        self.conf_bar.set(0)
        self.sev_lbl.configure(text="--", fg_color="#2B3648")
        self.desc_lbl.configure(text="Disease details will appear here after analysis.")
        for k in self.tab_frames:
            self._fill_tab(k, ["Results will appear after analysis."], numbered=False)

    def _render_result(self, dets):
        """Updates the right-hand panel and returns a summary dict."""
        if not dets:
            self.disease_lbl.configure(text="No disease detected")
            self.sub_lbl.configure(text="Try a clearer, well-lit leaf photo")
            self.icon_lbl.configure(text="✓", text_color="#22C55E")
            self.conf_lbl.configure(text="-- %")
            self.conf_bar.set(0)
            self.sev_lbl.configure(text="None", fg_color="#14532D")
            self.desc_lbl.configure(text="No detection boxes were returned for this image.")
            for k in self.tab_frames:
                self._fill_tab(k, ["No suggestions available."], numbered=False)
            return {"disease": "No disease detected", "confidence": 0.0,
                    "status": "No Detection", "severity": "-"}

        best = max(dets, key=lambda d: d["conf"])
        name = pretty_name(best["name"])
        conf = best["conf"] * 100
        same = [d for d in dets if d["name"] == best["name"]]
        area = min(1.0, sum(d["area"] for d in same))
        healthy = "healthy" in best["name"].lower()

        if healthy:
            sev_text, sev_color = "None", C_GREEN
        else:
            sev_text, sev_color = severity_from(area)

        info = get_info(best["name"])
        self.disease_lbl.configure(text=name)
        self.sub_lbl.configure(text="AI Analysis Complete")
        self.icon_lbl.configure(text="✓" if healthy else "!",
                                text_color="#22C55E" if healthy else C_ORANGE)
        self.conf_lbl.configure(text=f"{conf:.1f}%")
        self.conf_bar.set(min(1.0, best["conf"]))
        self.sev_lbl.configure(text=sev_text, fg_color=sev_color)
        self.desc_lbl.configure(text=info["description"])
        for k in self.tab_frames:
            self._fill_tab(k, info[k])
        self.tabs.set("Treatment")

        return {"disease": name, "confidence": conf,
                "status": "Healthy" if healthy else "Disease Detected",
                "severity": sev_text}

    # ---------------- analysis (single or many images) ----------------
    def analyze(self):
        if not self.image_paths:
            messagebox.showwarning("No image", "Please choose at least one image first.")
            return
        if self.model is None:
            messagebox.showinfo("Please wait", "The model is still loading...")
            return
        self.batch_results = {}
        self.analyze_btn.configure(state="disabled", text="⏳  Analyzing...")
        threading.Thread(target=self._infer_batch, args=(list(self.image_paths),),
                         daemon=True).start()

    def _infer_batch(self, paths):
        total = len(paths)
        failed = []
        for i, path in enumerate(paths, 1):
            self.after(0, lambda i=i: self.analyze_btn.configure(
                text=f"⏳  Analyzing {i}/{total}..."))
            try:
                res = self.model.predict(source=path, imgsz=IMG_SIZE, conf=CONF,
                                         device=DEVICE, verbose=False)[0]
                annotated = Image.fromarray(res.plot()[:, :, ::-1])
                H, W = res.orig_shape
                dets = []
                for b in res.boxes:
                    x1, y1, x2, y2 = b.xyxy[0].tolist()
                    dets.append({
                        "name": res.names[int(b.cls[0])],
                        "conf": float(b.conf[0]),
                        "area": max(0.0, (x2 - x1) * (y2 - y1) / (W * H)),
                    })
                self.after(0, self._show_result, path, annotated, dets)
            except Exception as e:
                failed.append(f"{os.path.basename(path)}: {e}")
        self.after(0, self._batch_done, total, failed)

    def _show_result(self, path, annotated, dets):
        self.batch_results[path] = (annotated, dets)
        if path in self.image_paths:
            self.current_index = self.image_paths.index(path)
        self._show_current()          # displays image + renders result

        rec = self._render_result(dets)
        rec["image"] = os.path.basename(path)
        rec["path"] = path
        rec["time"] = datetime.datetime.now().strftime("%d %b %Y, %H:%M")

        self.history.insert(0, rec)   # newest first
        self._add_history_row(rec)
        self._save_history()          # persists across restarts

    def _batch_done(self, total, failed):
        self.analyze_btn.configure(state="normal", text="⚡  Analyze with AI")
        if failed:
            messagebox.showerror("Some images failed", "\n".join(failed[:10]))
        elif total > 1:
            messagebox.showinfo("Analysis Complete",
                                f"{total} images processed.\nUse ◀ ▶ to browse the results.")

    # ---------------- export / clear ----------------
    def export_csv(self):
        if not self.history:
            messagebox.showwarning("No Data", "Please scan some images first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv",
                                            filetypes=[("CSV Files", "*.csv")],
                                            initialfile="KrishiMitra_Results.csv")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Image", "Disease", "Confidence", "Severity", "Status", "Time"])
            for h in self.history:
                w.writerow([h["image"], h["disease"], f'{h["confidence"]:.2f}%',
                            h["severity"], h["status"], h["time"]])
        messagebox.showinfo("Export Successful", f"Saved:\n{path}")

    def clear_history(self):
        if not self.history:
            return
        if messagebox.askyesno("Clear History", "Are you sure you want to clear the history?"):
            self.history.clear()
            for r in self.hist_rows:
                r.destroy()
            self.hist_rows.clear()
            self.hist_count.configure(text="0 images scanned")
            self._save_history()


if __name__ == "__main__":
    App().mainloop()