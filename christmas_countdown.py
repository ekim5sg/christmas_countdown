# christmas_countdown.py
import os
import json
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox

# Pillow is optional; app still runs without it (uses a vector Santa).
try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False

APP_TITLE = "🎅 Christmas Countdown"
CONFIG_FILE = "christmas_countdown_config.json"
CANVAS_W, CANVAS_H = 320, 220  # header art area

# ----------------------- Date helpers -----------------------
def this_year_christmas(now=None):
    now = now or datetime.now()
    # Midnight at the start of Dec 25 local time
    return datetime(year=now.year, month=12, day=25, hour=0, minute=0, second=0)

def next_year_christmas(now=None):
    now = now or datetime.now()
    return datetime(year=now.year + 1, month=12, day=25, hour=0, minute=0, second=0)

def roll_target(target, now=None):
    """If we've passed target, roll to next year."""
    now = now or datetime.now()
    return next_year_christmas(now) if now >= target else target

def breakdown(seconds):
    """Return (days, hours, minutes, seconds) non-negative."""
    if seconds < 0:
        seconds = 0
    days = seconds // 86400
    seconds %= 86400
    hours = seconds // 3600
    seconds %= 3600
    minutes = seconds // 60
    seconds %= 60
    return int(days), int(hours), int(minutes), int(seconds)

# ----------------------- Config -----------------------
def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_config(cfg):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        pass

# ----------------------- UI -----------------------
class CountdownApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        # Wider & taller per request
        self.geometry("840x832")
        self.minsize(780, 762)
        self.configure(bg="#113311")  # deep festive green

        # High DPI friendliness
        try:
            self.tk.call("tk", "scaling", 1.25)
        except tk.TclError:
            pass

        self.cfg = load_config()
        self.santa_path = self.cfg.get("santa_path", "")
        self.topmost_var = tk.BooleanVar(value=bool(self.cfg.get("always_on_top", False)))
        self.color_cycle = ["#125B50", "#184D47", "#1A3C40", "#0B8457", "#006E51"]
        self._cycle_idx = 0

        # Target handling
        self.target = roll_target(this_year_christmas())

        # Header canvas (gradient + Santa)
        self.header = tk.Canvas(self, width=CANVAS_W, height=CANVAS_H, highlightthickness=0)
        self.header.pack(fill="x", padx=12, pady=(12, 8))

        # Big countdown label
        self.count_lbl = tk.Label(
            self,
            text="-- days --:--:--",
            font=("Segoe UI Semibold", 34),
            fg="#fffdf7",
            bg="#113311",
            justify="center"
        )
        self.count_lbl.pack(pady=(8, 6))

        # Sub-label for exact target and friendly text
        self.sub_lbl = tk.Label(
            self,
            text="Counting down to Dec 25, 12:00 AM",
            font=("Segoe UI", 12),
            fg="#f5e6b3",
            bg="#113311",
            justify="center"
        )
        self.sub_lbl.pack(pady=(0, 12))

        # Progress ring canvas
        self.ring = tk.Canvas(self, width=260, height=300, bg="#113311", highlightthickness=0)
        self.ring.pack(pady=(0, 6))

        # Buttons
        btns = tk.Frame(self, bg="#113311")
        btns.pack(pady=(6, 2))

        self.pick_btn = tk.Button(
            btns, text="Change Image…", command=self.pick_image,
            font=("Segoe UI", 10), bg="#d31e1e", fg="white", activebackground="#b21a1a",
            relief="flat", padx=10, pady=6
        )
        self.pick_btn.grid(row=0, column=0, padx=6)

        self.reset_btn = tk.Button(
            btns, text="Reset to Current Year", command=self.reset_target,
            font=("Segoe UI", 10), bg="#0b8457", fg="white", activebackground="#086b46",
            relief="flat", padx=10, pady=6
        )
        self.reset_btn.grid(row=0, column=1, padx=6)

        self.topmost_chk = tk.Checkbutton(
            btns, text="Always on top", variable=self.topmost_var, command=self.apply_topmost,
            font=("Segoe UI", 10), bg="#113311", fg="#f5e6b3", activebackground="#113311",
            selectcolor="#113311", highlightthickness=0
        )
        self.topmost_chk.grid(row=0, column=2, padx=6)

        # Footer (two-line, wraps, centered)
        self.status = tk.Label(
            self, text="", font=("Consolas", 11), fg="#e3dac9", bg="#113311", justify="center"
        )
        self.status.pack(fill="x", padx=12, pady=(2, 10))

        # Bind resize so header stays centered and text wraps properly
        self.bind("<Configure>", self.on_resize)

        self.apply_topmost()
        self.draw_header()
        self.update_loop()

    # -------- Santa image / header drawing --------
    def draw_header(self):
        w = self.header.winfo_width() or CANVAS_W
        h = self.header.winfo_height() or CANVAS_H
        self.header.delete("all")

        # Festive gradient (red → gold)
        for i in range(h):
            t = i / max(1, h - 1)
            r1, g1, b1 = (167, 22, 22)
            r2, g2, b2 = (247, 215, 99)
            r = int(r1 + (r2 - r1) * t)
            g = int(g1 + (g2 - g1) * t)
            b = int(b1 + (b2 - b1) * t)
            self.header.create_line(0, i, w, i, fill=f"#{r:02x}{g:02x}{b:02x}")

        # Draw either an image or a vector Santa
        margin = 10
        box_w = min(260, w - 2 * margin)
        box_h = min(180, h - 2 * margin)
        cx, cy = w // 2, h // 2

        if self.santa_path and os.path.exists(self.santa_path) and PIL_AVAILABLE:
            try:
                img = Image.open(self.santa_path).convert("RGBA")
                img.thumbnail((box_w, box_h), Image.LANCZOS)
                self._tk_santa = ImageTk.PhotoImage(img)
                self.header.create_image(cx, cy, image=self._tk_santa)
            except Exception as e:
                self._draw_vector_santa(cx, cy, min(box_w, box_h))
                self.status.config(text=f"Image error, using vector Santa: {e}")
        else:
            self._draw_vector_santa(cx, cy, min(box_w, box_h))

        # Title text centered under the image
        self.header.create_text(
            cx, h - 8,
            text="Christmas Countdown",
            anchor="s",
            font=("Segoe UI Semibold", 18),
            fill="#6c0000"
        )

    def _draw_vector_santa(self, cx, cy, size):
        # Cute vector Santa using simple shapes
        s = size * 0.9
        beard_r = s * 0.40
        face_r = s * 0.26
        hat_h = s * 0.38

        # Beard
        self.header.create_oval(cx - beard_r, cy - beard_r + 12, cx + beard_r, cy + beard_r + 12,
                                fill="#ffffff", outline="#f4f4f4", width=2)
        # Face
        self.header.create_oval(cx - face_r, cy - face_r, cx + face_r, cy + face_r,
                                fill="#ffd7b5", outline="#f2c7a4", width=2)
        # Eyes
        eye_dx, eye_dy = face_r * 0.45, face_r * 0.15
        self.header.create_oval(cx - eye_dx - 5, cy - eye_dy - 5, cx - eye_dx + 5, cy - eye_dy + 5, fill="#222", outline="")
        self.header.create_oval(cx + eye_dx - 5, cy - eye_dy - 5, cx + eye_dx + 5, cy - eye_dy + 5, fill="#222", outline="")
        # Nose
        self.header.create_oval(cx - 6, cy, cx + 6, cy + 10, fill="#ffb199", outline="")
        # Hat (triangle)
        self.header.create_polygon(
            cx - face_r * 1.3, cy - face_r * 0.9,
            cx + face_r * 1.3, cy - face_r * 0.9,
            cx, cy - face_r - hat_h,
            fill="#d31e1e", outline="#9d0a0a", width=2
        )
        # Hat brim & pom
        self.header.create_rectangle(cx - face_r * 1.35, cy - face_r * 1.0, cx + face_r * 1.35, cy - face_r * 0.75,
                                     fill="#ffffff", outline="#f4f4f4", width=2)
        self.header.create_oval(cx - 10, cy - face_r - hat_h - 10, cx + 10, cy - face_r - hat_h + 10,
                                fill="#ffffff", outline="#f4f4f4", width=2)
        # Smile
        self.header.create_arc(cx - face_r * 0.6, cy + face_r * 0.1, cx + face_r * 0.6, cy + face_r * 0.9,
                               start=200, extent=140, style="arc", outline="#8b0000", width=3)

    # -------- Controls --------
    def pick_image(self):
        path = filedialog.askopenfilename(
            title="Choose a Santa image (PNG/JPG)",
            filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.webp;*.gif;*.bmp"), ("All files", "*.*")]
        )
        if not path:
            return
        if not PIL_AVAILABLE:
            messagebox.showinfo("Pillow required",
                                "To use a custom image, please install Pillow:\n\npip install pillow")
            return
        self.santa_path = path
        self.cfg["santa_path"] = self.santa_path
        save_config(self.cfg)
        self.draw_header()

    def reset_target(self):
        self.target = roll_target(this_year_christmas())
        self.status.config(text="Target reset to the current year's Christmas.")
        self.draw_ring()

    def apply_topmost(self):
        self.attributes("-topmost", bool(self.topmost_var.get()))
        self.cfg["always_on_top"] = bool(self.topmost_var.get())
        save_config(self.cfg)

    # -------- Resize & update loops --------
    def on_resize(self, event=None):
        """Keep header centered and text wrapping at current width."""
        self.draw_header()
        wrap = max(200, self.winfo_width() - 24)  # inner width minus margins
        # Allow long text to wrap nicely
        self.count_lbl.configure(wraplength=wrap - 80)
        self.sub_lbl.configure(wraplength=wrap - 80)
        self.status.configure(wraplength=wrap)

    def update_loop(self):
        now = datetime.now()
        self.target = roll_target(self.target, now)

        total_seconds = int((self.target - now).total_seconds())
        d, h, m, s = breakdown(total_seconds)

        # Color pulse
        self._cycle_idx = (self._cycle_idx + 1) % len(self.color_cycle)
        bg_col = self.color_cycle[self._cycle_idx]
        self.configure(bg=bg_col)
        self.ring.configure(bg=bg_col)

        # Text UI
        self.count_lbl.config(text=f"{d:>3} days  {h:02}:{m:02}:{s:02}")
        friendly = f"Counting down to Dec 25, 12:00 AM — {self.target.year}"
        self.sub_lbl.config(text=friendly)

        # Footer (two lines)
        self.status.config(
            text=(
                f"Local time: {now.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"Target:     {self.target.strftime('%Y-%m-%d %H:%M:%S')}"
            )
        )

        # Ring visual
        self.draw_ring()

        # Re-run
        self.after(250, self.update_loop)

    def draw_ring(self):
        self.ring.delete("all")
        # Percentage of time from previous Christmas → upcoming Christmas
        now = datetime.now()
        cur = this_year_christmas(now)
        prev = datetime(year=cur.year - 1, month=12, day=25)
        nxt = next_year_christmas(now) if now >= cur else cur

        span_total = (nxt - prev).total_seconds()
        span_passed = (now - prev).total_seconds()
        pct = max(0.0, min(1.0, span_passed / span_total))

        # Draw backdrop circle
        cx, cy, r = 130, 130, 100
        width = 22
        self.ring.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#2a2a2a", width=width)

        # Draw progress arc (red→gold gradient segments)
        segs = 100
        angle_start = -90.0
        angle_end = angle_start + 360.0 * pct
        for i in range(segs):
            t0 = i / segs
            t1 = (i + 1) / segs
            ang0 = angle_start + (angle_end - angle_start) * t0
            ang1 = angle_start + (angle_end - angle_start) * t1
            if ang1 <= angle_start + 0.5:
                continue
            # color interp
            r1, g1, b1 = (211, 30, 30)   # red
            r2, g2, b2 = (247, 215, 99)  # gold
            rr = int(r1 + (r2 - r1) * t1)
            gg = int(g1 + (g2 - g1) * t1)
            bb = int(b1 + (b2 - b1) * t1)
            col = f"#{rr:02x}{gg:02x}{bb:02x}"
            bbox = (cx - r, cy - r, cx + r, cy + r)
            # No capstyle here (Tk arcs don't support it)
            self.ring.create_arc(*bbox, start=ang0, extent=(ang1 - ang0),
                                 style="arc", outline=col, width=width)

        # Center label
        self.ring.create_text(cx, cy, text="🎄", font=("Segoe UI Emoji", 50))
        self.ring.create_text(cx, cy + 58, text=f"{int(pct*100):d}%", font=("Segoe UI", 14), fill="#fff9d6")

# ----------------------- Run -----------------------
if __name__ == "__main__":
    # Preload santa.png if present next to the script BEFORE creating the window,
    # so it shows on the very first run.
    default_img = os.path.join(os.path.dirname(__file__), "santa.png")
    if os.path.exists(default_img):
        cfg = load_config()
        cfg["santa_path"] = default_img
        save_config(cfg)

    app = CountdownApp()
    app.mainloop()
