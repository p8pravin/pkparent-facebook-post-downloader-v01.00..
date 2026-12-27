import os
import sys
import re
import json
import time
import html
import shutil
import zipfile
import threading
import subprocess
import importlib.util
from pathlib import Path
from urllib.parse import urlparse, unquote

# ==============================================================================
# 1. AUTO-BOOTSTRAP & SILENT DEPENDENCY INSTALLER (Python 3.15 Ready)
# ==============================================================================
REQUIRED_PACKAGES = {
    "yt_dlp": "yt-dlp",
    "gallery_dl": "gallery-dl",
    "requests": "requests",
    "bs4": "beautifulsoup4",
    "PIL": "Pillow",
}

def bootstrap_dependencies():
    missing = []
    for mod_name, pip_name in REQUIRED_PACKAGES.items():
        if importlib.util.find_spec(mod_name) is None:
            missing.append(pip_name)
    if missing:
        startupinfo = None
        if os.name == "nt":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "--upgrade", *missing],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                startupinfo=startupinfo,
            )
        except Exception:
            pass

bootstrap_dependencies()

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import requests

try:
    import yt_dlp
except ImportError:
    yt_dlp = None

try:
    import gallery_dl
except ImportError:
    gallery_dl = None

# ==============================================================================
# 2. CONFIGURATION, PATHS & LOGIN SITES DATABASE
# ==============================================================================
APP_TITLE = "pkparent facebook post downloader v01.00.."
APP_DIR = Path.home() / ".umd_pro_v16"
APP_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_FILE = APP_DIR / "config.json"

DEFAULT_DOWNLOAD_DIR = str(Path.home() / "Downloads" / "pkparent facebook photos hai")
os.makedirs(DEFAULT_DOWNLOAD_DIR, exist_ok=True)

SUPPORTED_LOGIN_SITES = [
    ("YouTube", "https://youtube.com"),
    ("Facebook", "https://facebook.com"),
    ("Instagram", "https://instagram.com"),
    ("X (Twitter)", "https://x.com"),
    ("Reddit", "https://reddit.com"),
    ("TikTok", "https://tiktok.com"),
    ("Pinterest", "https://pinterest.com"),
    ("Vimeo", "https://vimeo.com"),
    ("Twitch", "https://twitch.tv"),
    ("Dailymotion", "https://dailymotion.com"),
    ("SoundCloud", "https://soundcloud.com"),
    ("Bilibili", "https://bilibili.com"),
    ("VK", "https://vk.com"),
    ("Tumblr", "https://tumblr.com"),
    ("Flickr", "https://flickr.com"),
    ("DeviantArt", "https://deviantart.com"),
    ("Patreon", "https://patreon.com"),
    ("Imgur", "https://imgur.com"),
    ("Custom URL...", "custom"),
]

# ==============================================================================
# 3. MAIN APPLICATION CLASS
# ==============================================================================
class UniversalMediaDownloaderProV16:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("980x780")
        self.root.minsize(900, 700)
        self.root.configure(bg="#0f172a")

        self.config = self._load_config()
        self.download_dir = tk.StringVar(value=self.config.get("download_dir", DEFAULT_DOWNLOAD_DIR))
        self.url_var = tk.StringVar()
        self.quality_var = tk.StringVar(value="Best Available (No-FFmpeg Safe)")
        self.mode_var = tk.StringVar(value="Auto Detect (Video / Photo Album ZIP)")
        self.cookie_browser_var = tk.StringVar(value=self.config.get("cookie_browser", "None"))
        self.custom_cookie_file = tk.StringVar(value=self.config.get("custom_cookie_file", ""))

        self.scanned_info = None
        self.is_busy = False
        self.cancel_flag = False

        self._setup_styles()
        self._build_ui()
        self._check_environment()

    def _load_config(self):
        if CONFIG_FILE.exists():
            try:
                return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_config(self):
        self.config["download_dir"] = self.download_dir.get()
        self.config["cookie_browser"] = self.cookie_browser_var.get()
        self.config["custom_cookie_file"] = self.custom_cookie_file.get()
        try:
            CONFIG_FILE.write_text(json.dumps(self.config, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#0f172a", borderwidth=0)
        style.configure("TNotebook.Tab", background="#1e293b", foreground="#e2e8f0", padding=[16, 8], font=("Segoe UI", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#3b82f6")], foreground=[("selected", "#ffffff")])
        style.configure("TFrame", background="#0f172a")
        style.configure("Card.TFrame", background="#1e293b", relief="flat")
        style.configure("TLabel", background="#0f172a", foreground="#f8fafc", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#1e293b", foreground="#f8fafc", font=("Segoe UI", 10))
        style.configure("Header.TLabel", background="#0f172a", foreground="#38bdf8", font=("Segoe UI", 15, "bold"))
        style.configure("Horizontal.TProgressbar", troughcolor="#1e293b", background="#22c55e", thickness=14)

    def _create_custom_dark_dropdown(self, parent, variable, options, text_color="#38bdf8", border_color="#38bdf8", width=38):
        container = tk.Frame(parent, bg=border_color, padx=1, pady=1)

        def _format_label(val):
            return f"  {val}   ▼"

        display_var = tk.StringVar(value=_format_label(variable.get()))

        mb = tk.Menubutton(
            container,
            textvariable=display_var,
            bg="#090d16",
            fg=text_color,
            activebackground="#1e3a8a",
            activeforeground="#ffffff",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            width=width,
            anchor="w",
            pady=6,
            cursor="hand2",
        )
        mb.pack(fill="both", expand=True)

        menu = tk.Menu(
            mb,
            tearoff=0,
            bg="#090d16",
            fg="#f8fafc",
            activebackground="#2563eb",
            activeforeground="#ffffff",
            font=("Segoe UI", 9, "bold"),
            borderwidth=1,
        )

        def _select(opt):
            variable.set(opt)
            display_var.set(_format_label(opt))

        for opt in options:
            menu.add_command(label=f"  {opt}  ", command=lambda o=opt: _select(o))

        mb["menu"] = menu
        return container

    def _build_ui(self):
        header_frame = ttk.Frame(self.root, padding=(16, 12, 16, 6))
        header_frame.pack(fill="x")

        ttk.Label(header_frame, text=f"⚡ {APP_TITLE}", style="Header.TLabel").pack(side="left")

        self.status_badge = tk.Label(
            header_frame,
            text="● READY",
            bg="#14532d",
            fg="#4ade80",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=4,
        )
        self.status_badge.pack(side="right")

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=16, pady=(4, 14))

        self.tab_downloader = ttk.Frame(self.notebook, padding=12)
        self.tab_login = ttk.Frame(self.notebook, padding=12)
        self.tab_settings = ttk.Frame(self.notebook, padding=12)

        self.notebook.add(self.tab_downloader, text="📥 Media & Album Downloader")
        self.notebook.add(self.tab_login, text="🔐 Login & Session Manager (18+ Sites)")
        self.notebook.add(self.tab_settings, text="⚙️ Engine & Settings")

        self._build_downloader_tab()
        self._build_login_tab()
        self._build_settings_tab()

    # --------------------------------------------------------------------------
    # TAB 1: DOWNLOADER
    # --------------------------------------------------------------------------
    def _build_downloader_tab(self):
        url_card = ttk.Frame(self.tab_downloader, style="Card.TFrame", padding=12)
        url_card.pack(fill="x", pady=(0, 8))

        ttk.Label(url_card, text="Paste Video, Reel, Post, or Photo Album URL:", style="Card.TLabel", font=("Segoe UI", 10, "bold")).pack(anchor="w")

        input_row = ttk.Frame(url_card, style="Card.TFrame")
        input_row.pack(fill="x", pady=(6, 0))

        self.url_entry = tk.Entry(
            input_row,
            textvariable=self.url_var,
            font=("Segoe UI", 11),
            bg="#090d16",
            fg="#f8fafc",
            insertbackground="#38bdf8",
            relief="flat",
            highlightthickness=1,
            highlightbackground="#334155",
            highlightcolor="#38bdf8",
        )
        self.url_entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))

        tk.Button(
            input_row, text="📋 Paste", command=self._paste_url,
            bg="#334155", fg="#f8fafc", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=5, cursor="hand2"
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            input_row, text="✖ Clear", command=self._clear_all,
            bg="#475569", fg="#f8fafc", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=5, cursor="hand2"
        ).pack(side="left")

        opt_card = ttk.Frame(self.tab_downloader, style="Card.TFrame", padding=12)
        opt_card.pack(fill="x", pady=(0, 8))

        grid_f = ttk.Frame(opt_card, style="Card.TFrame")
        grid_f.pack(fill="x")

        ttk.Label(grid_f, text="Download Mode:", style="Card.TLabel", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=3)
        mode_options = [
            "Auto Detect (Video / Photo Album ZIP)",
            "Video / Audio Only (yt-dlp)",
            "Photo Album / Gallery -> Sequence .ZIP (gallery-dl)",
        ]
        self.mode_menu = self._create_custom_dark_dropdown(
            grid_f, self.mode_var, mode_options, text_color="#38bdf8", border_color="#38bdf8", width=40
        )
        self.mode_menu.grid(row=0, column=1, sticky="w", padx=(0, 18), pady=3)

        ttk.Label(grid_f, text="Quality Preset:", style="Card.TLabel", font=("Segoe UI", 10, "bold")).grid(row=0, column=2, sticky="w", padx=(0, 8), pady=3)
        quality_options = [
            "Best Available (No-FFmpeg Safe)",
            "Best Original (Auto Merge if FFmpeg present)",
            "1080p Full HD (MP4)",
            "720p HD (MP4)",
            "480p SD (MP4)",
            "360p Data Saver (MP4)",
            "Audio Only (Best M4A / MP3)",
        ]
        self.quality_menu = self._create_custom_dark_dropdown(
            grid_f, self.quality_var, quality_options, text_color="#4ade80", border_color="#22c55e", width=36
        )
        self.quality_menu.grid(row=0, column=3, sticky="w", pady=3)

        folder_row = ttk.Frame(opt_card, style="Card.TFrame")
        folder_row.pack(fill="x", pady=(10, 0))

        ttk.Label(folder_row, text="Save Folder:", style="Card.TLabel", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 8))
        tk.Entry(
            folder_row,
            textvariable=self.download_dir,
            font=("Segoe UI", 9),
            bg="#090d16",
            fg="#e2e8f0",
            relief="flat",
            highlightthickness=1,
            highlightbackground="#334155",
        ).pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))

        tk.Button(
            folder_row, text="📁 Browse", command=self._browse_folder,
            bg="#334155", fg="#f8fafc", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4, cursor="hand2"
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            folder_row, text="📂 Open Folder", command=self._open_download_folder,
            bg="#0284c7", fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4, cursor="hand2"
        ).pack(side="left")

        btn_row = ttk.Frame(self.tab_downloader)
        btn_row.pack(fill="x", pady=(0, 8))

        self.btn_scan = tk.Button(
            btn_row,
            text="🔍 1. Scan & Analyze URL",
            command=self.start_scan,
            bg="#2563eb",
            fg="#ffffff",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=18,
            pady=8,
            cursor="hand2",
        )
        self.btn_scan.pack(side="left", padx=(0, 10))

        self.btn_download = tk.Button(
            btn_row,
            text="⬇️ 2. Start Download Now",
            command=self.start_download,
            bg="#16a34a",
            fg="#ffffff",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=20,
            pady=8,
            cursor="hand2",
        )
        self.btn_download.pack(side="left", padx=(0, 10))

        self.btn_stop = tk.Button(
            btn_row,
            text="⏹ Stop",
            command=self.stop_task,
            bg="#dc2626",
            fg="#ffffff",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=14,
            pady=8,
            cursor="hand2",
        )
        self.btn_stop.pack(side="left")

        legend_lbl = tk.Label(
            btn_row,
            text="🟡 In Progress   |   🟢 Completed   |   🔴 Failed / Error",
            bg="#0f172a",
            fg="#cbd5e1",
            font=("Segoe UI", 9, "bold"),
        )
        legend_lbl.pack(side="right")

        scan_card = ttk.Frame(self.tab_downloader, style="Card.TFrame", padding=10)
        scan_card.pack(fill="x", pady=(0, 8))

        ttk.Label(scan_card, text="📋 Scan Result & Found Media Details:", style="Card.TLabel", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.scan_details_box = tk.Text(
            scan_card,
            height=5,
            bg="#090d16",
            fg="#e2e8f0",
            font=("Segoe UI", 9),
            relief="flat",
            padx=10,
            pady=6,
            wrap="word",
        )
        self.scan_details_box.pack(fill="x", pady=(4, 0))
        self.scan_details_box.insert("1.0", "No URL scanned yet. Paste a link and click '1. Scan & Analyze URL' to inspect full details before downloading.")
        self.scan_details_box.config(state="disabled")

        prog_frame = ttk.Frame(self.tab_downloader)
        prog_frame.pack(fill="x", pady=(0, 6))

        self.progress_var = tk.DoubleVar(value=0.0)
        self.progress_bar = ttk.Progressbar(prog_frame, variable=self.progress_var, maximum=100, style="Horizontal.TProgressbar")
        self.progress_bar.pack(fill="x", side="left", expand=True, padx=(0, 10))

        self.progress_label = ttk.Label(prog_frame, text="0%", font=("Segoe UI", 9, "bold"), width=8)
        self.progress_label.pack(side="right")

        ttk.Label(self.tab_downloader, text="Live Activity Console (Yellow = Working | Green = Done | Red = Not Done):", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.log_box = scrolledtext.ScrolledText(
            self.tab_downloader,
            height=11,
            bg="#020617",
            fg="#facc15",
            font=("Consolas", 9),
            relief="flat",
            padx=10,
            pady=8,
        )
        self.log_box.pack(fill="both", expand=True, pady=(4, 0))
        self.log_box.tag_config("PROGRESS", foreground="#facc15")
        self.log_box.tag_config("DONE", foreground="#4ade80")
        self.log_box.tag_config("FAILED", foreground="#f87171")

    # --------------------------------------------------------------------------
    # TAB 2: LOGIN & SESSION MANAGER
    # --------------------------------------------------------------------------
    def _build_login_tab(self):
        info_card = ttk.Frame(self.tab_login, style="Card.TFrame", padding=14)
        info_card.pack(fill="x", pady=(0, 12))

        ttk.Label(
            info_card,
            text="🔐 Authenticated Downloads (Private Groups, Reels, Age-Restricted & High-Res Albums)",
            style="Card.TLabel",
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w")
        ttk.Label(
            info_card,
            text="Select your logged-in browser below so UMD Pro v16 can automatically reuse your active session cookies, OR import a Netscape cookies.txt file.",
            style="Card.TLabel",
            foreground="#94a3b8",
        ).pack(anchor="w", pady=(4, 0))

        browser_card = ttk.Frame(self.tab_login, style="Card.TFrame", padding=14)
        browser_card.pack(fill="x", pady=(0, 12))

        row1 = ttk.Frame(browser_card, style="Card.TFrame")
        row1.pack(fill="x", pady=4)
        ttk.Label(row1, text="Extract Cookies From Browser:", style="Card.TLabel", font=("Segoe UI", 10, "bold"), width=28).pack(side="left")

        browser_options = ["None", "chrome", "edge", "firefox", "brave", "opera", "vivaldi", "chromium"]
        self.browser_menu = self._create_custom_dark_dropdown(
            row1, self.cookie_browser_var, browser_options, text_color="#facc15", border_color="#eab308", width=24
        )
        self.browser_menu.pack(side="left", padx=(0, 12))

        tk.Button(
            row1, text="💾 Save Cookie Settings", command=self._save_cookie_pref,
            bg="#16a34a", fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=5, cursor="hand2"
        ).pack(side="left")

        row2 = ttk.Frame(browser_card, style="Card.TFrame")
        row2.pack(fill="x", pady=(10, 4))
        ttk.Label(row2, text="Or Custom cookies.txt File:", style="Card.TLabel", font=("Segoe UI", 10, "bold"), width=28).pack(side="left")
        tk.Entry(
            row2,
            textvariable=self.custom_cookie_file,
            bg="#090d16",
            fg="#e2e8f0",
            relief="flat",
            highlightthickness=1,
            highlightbackground="#334155",
        ).pack(side="left", fill="x", expand=True, ipady=4, padx=(0, 8))

        tk.Button(
            row2, text="📂 Select .txt", command=self._pick_cookie_file,
            bg="#334155", fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4, cursor="hand2"
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            row2, text="✖ Clear", command=lambda: [self.custom_cookie_file.set(""), self._save_config()],
            bg="#475569", fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", padx=8, pady=4, cursor="hand2"
        ).pack(side="left")

        sites_card = ttk.Frame(self.tab_login, style="Card.TFrame", padding=14)
        sites_card.pack(fill="both", expand=True)

        ttk.Label(
            sites_card,
            text="Quick Login Portal (Opens Site in Your Browser to Sign In):",
            style="Card.TLabel",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", pady=(0, 10))

        grid_frame = ttk.Frame(sites_card, style="Card.TFrame")
        grid_frame.pack(fill="both", expand=True)

        for idx, (name, url) in enumerate(SUPPORTED_LOGIN_SITES):
            r, c = divmod(idx, 4)
            btn = tk.Button(
                grid_frame,
                text=f"🌐 {name}",
                command=lambda u=url, n=name: self._open_login_site(n, u),
                bg="#090d16",
                fg="#38bdf8",
                activebackground="#1e293b",
                activeforeground="#ffffff",
                font=("Segoe UI", 9, "bold"),
                relief="flat",
                pady=8,
                cursor="hand2",
            )
            btn.grid(row=r, column=c, sticky="nsew", padx=5, pady=5)

        for c in range(4):
            grid_frame.columnconfigure(c, weight=1)

    # --------------------------------------------------------------------------
    # TAB 3: SETTINGS & DIAGNOSTICS
    # --------------------------------------------------------------------------
    def _build_settings_tab(self):
        card = ttk.Frame(self.tab_settings, style="Card.TFrame", padding=16)
        card.pack(fill="x", pady=(0, 12))

        ttk.Label(card, text="🛠️ System & Engine Health Check", style="Card.TLabel", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 8))

        self.diag_label = ttk.Label(card, text="Checking components...", style="Card.TLabel", justify="left")
        self.diag_label.pack(anchor="w", pady=(0, 12))

        btn_f = ttk.Frame(card, style="Card.TFrame")
        btn_f.pack(anchor="w")

        tk.Button(
            btn_f, text="🔄 Update yt-dlp & gallery-dl Engines", command=self._update_engines,
            bg="#2563eb", fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", padx=14, pady=6, cursor="hand2"
        ).pack(side="left", padx=(0, 10))

        tk.Button(
            btn_f, text="🩺 Re-Check Environment", command=self._check_environment,
            bg="#334155", fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", padx=14, pady=6, cursor="hand2"
        ).pack(side="left")

    # --------------------------------------------------------------------------
    # HELPER METHODS, SMART REDIRECT RESOLVER & DEEP FACEBOOK EXTRACTOR
    # --------------------------------------------------------------------------
    def log(self, msg: str, status: str = "PROGRESS"):
        timestamp = time.strftime("%H:%M:%S")
        icon = {"PROGRESS": "🟡 [PROGRESS]", "DONE": "🟢 [DONE]", "FAILED": "🔴 [FAILED]"}.get(status, "•")
        def _append():
            self.log_box.insert("end", f"[{timestamp}] {icon} {msg}\n", status)
            self.log_box.see("end")
        self.root.after(0, _append)

    def set_scan_details(self, text: str):
        def _upd():
            self.scan_details_box.config(state="normal")
            self.scan_details_box.delete("1.0", "end")
            self.scan_details_box.insert("1.0", text)
            self.scan_details_box.config(state="disabled")
        self.root.after(0, _upd)

    def _build_authenticated_session(self) -> requests.Session:
        """Builds a requests Session using browser cookies (via yt-dlp's cookie loader) or cookies.txt."""
        sess = requests.Session()
        sess.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
        })
        if yt_dlp:
            try:
                opts = self._get_ytdlp_base_opts()
                if "cookiefile" in opts or "cookiesfrombrowser" in opts:
                    with yt_dlp.YoutubeDL(opts) as ydl:
                        if ydl.cookiejar:
                            sess.cookies = ydl.cookiejar
            except Exception as e:
                self.log(f"Browser cookie load note (close browser if locked): {e}", "PROGRESS")
        return sess

    def _resolve_share_url(self, url: str) -> str:
        """Resolves Facebook /share/p/, /share/r/, /share/v/, fb.watch, or short URLs."""
        u_low = url.lower()
        needs_resolve = any(k in u_low for k in [
            "facebook.com",
            "fb.watch/",
            "tiktok.com",
            "tiktok.com",
            "pin.it/",
            "redd.it/",
            "t.co/",
            "bit.ly/",
        ])
        if not needs_resolve:
            return url

        self.log("Short / Share link detected. Resolving to direct post URL...", "PROGRESS")
        sess = self._build_authenticated_session()
        try:
            resp = sess.get(url, allow_redirects=True, timeout=20)
            final_url = resp.url

            if "facebook.com" in final_url and "next=" in final_url:
                match = re.search(r"next=([^&]+)", final_url)
                if match:
                    final_url = unquote(match.group(1))

            if "/share/" in final_url and resp.text:
                og_match = re.search(r'<meta[^>]+property=["\']og:url["\'][^>]+content=["\']([^"\']+)["\']', resp.text, re.I)
                if not og_match:
                    og_match = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)["\']', resp.text, re.I)
                if not og_match:
                    # Search embedded JSON permalink in Facebook HTML
                    json_url = re.search(r'"url"\s*:\s*"(https:\\/\\/www\.facebook\.com\\/[^"]+)"', resp.text)
                    if json_url:
                        final_url = json_url.group(1).replace("\\/", "/")
                else:
                    final_url = html.unescape(og_match.group(1))

            if final_url and final_url != url and "/share/" not in final_url:
                self.log(f"Resolved to Direct URL: {final_url}", "DONE")
                self.root.after(0, lambda: self.url_var.set(final_url))
                return final_url
        except Exception as e:
            self.log(f"Redirect check note: {e}", "PROGRESS")

        return url

    def _deep_extract_facebook_images(self, url: str) -> list:
        """Deep HTML/JSON fallback extractor for Facebook posts & group albums."""
        sess = self._build_authenticated_session()
        found = []
        seen_ids = set()

        # Try both facebook.com and facebook.com for complete post image extraction
        urls_to_try = [url]
        if "facebook.com" in url:
            urls_to_try.append(url.replace("facebook.com", "facebook.com"))

        for target in urls_to_try:
            try:
                resp = sess.get(target, timeout=20)
                page_html = resp.text
                if not page_html:
                    continue

                # Extract high-res scontent image URLs embedded in page JSON / HTML
                raw_imgs = re.findall(r'https?:\\?/\\?/scontent[^"\'\s<>\\]+\.(?:jpg|jpeg|png|webp)[^"\'\s<>\\]*', page_html, re.I)
                for raw in raw_imgs:
                    clean_u = html.unescape(raw.replace("\\/", "/").replace("\\u0025", "%"))
                    # Filter out tiny profile icons/emojis (e.g. p50x50, s32x32, emoji.php)
                    if any(skip in clean_u for skip in ["p50x50", "p32x32", "s32x32", "s40x40", "p40x40", "emoji", "rsrc.php"]):
                        continue
                    base_key = clean_u.split("?")[0].split("/")[-1]
                    if base_key and base_key not in seen_ids:
                        seen_ids.add(base_key)
                        found.append(clean_u)
            except Exception:
                continue

        return found

    def show_summary_popup(self, title: str, done_items: list, failed_items: list, extra_note: str = ""):
        def _popup():
            win = tk.Toplevel(self.root)
            win.title(title)
            win.geometry("540x430")
            win.configure(bg="#0f172a")
            win.transient(self.root)
            win.grab_set()

            tk.Label(
                win,
                text=f"📊 {title}",
                bg="#0f172a",
                fg="#38bdf8",
                font=("Segoe UI", 12, "bold"),
            ).pack(anchor="w", padx=16, pady=(14, 6))

            txt = scrolledtext.ScrolledText(
                win,
                bg="#020617",
                fg="#e2e8f0",
                font=("Segoe UI", 10),
                relief="flat",
                padx=12,
                pady=10,
                wrap="word",
            )
            txt.pack(fill="both", expand=True, padx=16, pady=6)
            txt.tag_config("GREEN", foreground="#4ade80", font=("Segoe UI", 10, "bold"))
            txt.tag_config("RED", foreground="#f87171", font=("Segoe UI", 10, "bold"))
            txt.tag_config("INFO", foreground="#cbd5e1", font=("Segoe UI", 9))

            txt.insert("end", "✅ JO HO GAYA (COMPLETED):\n", "GREEN")
            if done_items:
                for item in done_items:
                    txt.insert("end", f"  • {item}\n", "GREEN")
            else:
                txt.insert("end", "  • Koi bhi item complete nahi ho paya.\n", "INFO")

            txt.insert("end", "\n❌ JO NAHI HUA (FAILED / NOT DONE):\n", "RED")
            if failed_items:
                for item in failed_items:
                    txt.insert("end", f"  • {item}\n", "RED")
            else:
                txt.insert("end", "  • Koi error nahi aaya — sab kuch safaltapoorvak poora hua!\n", "INFO")

            if extra_note:
                txt.insert("end", f"\n📁 Details / Location:\n{extra_note}\n", "INFO")

            txt.config(state="disabled")

            tk.Button(
                win,
                text="OK, Got It",
                command=win.destroy,
                bg="#2563eb",
                fg="#ffffff",
                font=("Segoe UI", 10, "bold"),
                relief="flat",
                padx=22,
                pady=6,
                cursor="hand2",
            ).pack(pady=(6, 14))

        self.root.after(0, _popup)

    def set_status(self, text: str, color_type: str = "READY"):
        colors = {
            "READY": ("#14532d", "#4ade80"),
            "WORKING": ("#713f12", "#facc15"),
            "ERROR": ("#7f1d1d", "#f87171"),
        }
        bg, fg = colors.get(color_type, ("#14532d", "#4ade80"))
        self.root.after(0, lambda: self.status_badge.config(text=f"● {text}", bg=bg, fg=fg))

    def set_progress(self, pct: float):
        pct = max(0.0, min(100.0, pct))
        def _upd():
            self.progress_var.set(pct)
            self.progress_label.config(text=f"{pct:.1f}%")
        self.root.after(0, _upd)

    def _paste_url(self):
        try:
            clip = self.root.clipboard_get().strip()
            if clip:
                self.url_var.set(clip)
                self.log(f"URL pasted into input box: {clip}", "DONE")
        except Exception:
            self.log("Clipboard is empty or unreadable.", "FAILED")

    def _clear_all(self):
        self.url_var.set("")
        self.scanned_info = None
        self.set_progress(0)
        self.set_scan_details("Cleared. Paste a new URL and click '1. Scan & Analyze URL'.")

    def _browse_folder(self):
        folder = filedialog.askdirectory(initialdir=self.download_dir.get())
        if folder:
            self.download_dir.set(folder)
            self._save_config()

    def _open_download_folder(self):
        path = self.download_dir.get()
        os.makedirs(path, exist_ok=True)
        if os.name == "nt":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])

    def _save_cookie_pref(self):
        self._save_config()
        self.log(f"Cookie source saved: Browser='{self.cookie_browser_var.get()}'", "DONE")
        messagebox.showinfo("Saved", "Login & cookie settings saved!")

    def _pick_cookie_file(self):
        f = filedialog.askopenfilename(title="Select cookies.txt", filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")])
        if f:
            self.custom_cookie_file.set(f)
            self._save_config()
            self.log(f"Custom cookie file linked: {f}", "DONE")

    def _open_login_site(self, name: str, url: str):
        import webbrowser
        if url == "custom":
            win = tk.Toplevel(self.root)
            win.title("Open Custom Site Login")
            win.geometry("420x150")
            win.configure(bg="#1e293b")
            tk.Label(win, text="Enter website URL to sign in:", bg="#1e293b", fg="#f8fafc", font=("Segoe UI", 10)).pack(pady=(16, 6))
            ent = tk.Entry(win, width=48, bg="#090d16", fg="#f8fafc", insertbackground="#38bdf8")
            ent.insert(0, "https://")
            ent.pack(pady=4, ipady=4)
            def _go():
                target = ent.get().strip()
                if target:
                    webbrowser.open(target)
                    self.log(f"Opened custom login page: {target}", "DONE")
                win.destroy()
            tk.Button(win, text="Open in Browser", command=_go, bg="#2563eb", fg="#ffffff", relief="flat", padx=12, pady=4).pack(pady=10)
        else:
            webbrowser.open(url)
            self.log(f"Opened {name} in browser. Sign in there, then choose your browser in Cookie Settings.", "DONE")

    def _check_environment(self):
        py_ver = sys.version.split()[0]
        ffmpeg_path = shutil.which("ffmpeg")
        yt_status = getattr(yt_dlp, "version", None).__version__ if yt_dlp else "Not Installed"
        gdl_status = getattr(gallery_dl, "__version__", "Installed") if gallery_dl else "Not Installed"

        info_text = (
            f"• Python Version: {py_ver}\n"
            f"• yt-dlp Engine: {yt_status}\n"
            f"• gallery-dl Engine: {gdl_status}\n"
            f"• FFmpeg Status: {'Installed (' + ffmpeg_path + ')' if ffmpeg_path else 'Not Found (Auto No-FFmpeg Safe Mode Active)'}\n"
            f"• Active Download Path: {self.download_dir.get()}"
        )
        self.diag_label.config(text=info_text)
        self.log(f"System Ready | Python {py_ver} | FFmpeg: {'Yes' if ffmpeg_path else 'No (Safe Fallback Active)'}", "DONE")

    def _update_engines(self):
        if self.is_busy:
            return
        self.is_busy = True
        self.set_status("UPDATING ENGINES", "WORKING")
        self.log("Updating yt-dlp and gallery-dl in background...", "PROGRESS")

        def _worker():
            try:
                startupinfo = None
                if os.name == "nt":
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                subprocess.check_call(
                    [sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp", "gallery-dl"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    startupinfo=startupinfo,
                )
                self.log("Engines updated successfully! Restart app to use newest build.", "DONE")
            except Exception as e:
                self.log(f"Engine update failed: {e}", "FAILED")
            finally:
                self.is_busy = False
                self.set_status("READY", "READY")

        threading.Thread(target=_worker, daemon=True).start()

    # --------------------------------------------------------------------------
    # SMART URL DETECTION, SCANNING & DOWNLOAD WORKERS
    # --------------------------------------------------------------------------
    def _is_gallery_url(self, url: str) -> bool:
        u = url.lower()
        # Smart Guard: Video-only domains NEVER go to gallery-dl even if Photo Album mode was left selected
        strict_video_domains = ["youtube.com", "youtu.be", "/reel/", "/reels/", "/watch", "/videos/", "tiktok.com", "vimeo.com", "dailymotion.com", "twitch.tv"]
        if any(v in u for v in strict_video_domains):
            return False

        mode = self.mode_var.get()
        if "Photo Album" in mode:
            return True
        if "Video / Audio" in mode:
            return False

        gallery_hints = [
            "facebook.com",
            "facebook.com",
            "facebook.com",
            "facebook.com",
            "/posts/",
            "instagram.com",
            "pinterest.com",
            "imgur.com",
            "imgur.com",
            "reddit.com",
            "flickr.com",
            "deviantart.com",
        ]
        return any(h in u for h in gallery_hints)

    def _get_ytdlp_base_opts(self):
        opts = {
            "quiet": True,
            "no_warnings": True,
            "nocheckcertificate": True,
            "ignoreerrors": False,
        }
        c_file = self.custom_cookie_file.get().strip()
        c_browser = self.cookie_browser_var.get().strip()
        if c_file and os.path.isfile(c_file):
            opts["cookiefile"] = c_file
        elif c_browser and c_browser != "None":
            opts["cookiesfrombrowser"] = (c_browser,)
        return opts

    def start_scan(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("Missing URL", "Please paste a valid link first.")
            return
        if self.is_busy:
            return

        self.is_busy = True
        self.cancel_flag = False
        self.set_status("SCANNING", "WORKING")
        self.set_progress(15)
        self.set_scan_details("🟡 Scanning URL and resolving redirects... Please wait.")
        self.log(f"Scanning URL: {url}", "PROGRESS")

        threading.Thread(target=self._scan_worker, args=(url,), daemon=True).start()

    def _scan_worker(self, raw_url: str):
        url = self._resolve_share_url(raw_url)
        domain = urlparse(url).netloc.replace("www.", "") or "Website"
        try:
            if self._is_gallery_url(url):
                self.log("Inspecting Photo Album / Post Gallery URLs...", "PROGRESS")
                self.set_progress(45)

                cmd = [sys.executable, "-m", "gallery_dl", "--get-urls"]
                c_file = self.custom_cookie_file.get().strip()
                c_browser = self.cookie_browser_var.get().strip()
                if c_file and os.path.isfile(c_file):
                    cmd.extend(["--cookies", c_file])
                elif c_browser and c_browser != "None":
                    cmd.extend(["--cookies-from-browser", c_browser])
                cmd.append(url)

                startupinfo = None
                if os.name == "nt":
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

                proc = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    startupinfo=startupinfo,
                    timeout=45,
                )
                found_urls = [line.strip() for line in proc.stdout.splitlines() if line.strip().startswith("http")]

                # Deep Facebook Fallback if gallery-dl returns 0 items
                if not found_urls and "facebook.com" in url.lower():
                    self.log("Running Deep Facebook HTML/Album scanner fallback...", "PROGRESS")
                    found_urls = self._deep_extract_facebook_images(url)

                self.set_progress(100)
                if found_urls:
                    summary_text = (
                        f"• Platform / Site: {domain}\n"
                        f"• Resolved Direct URL: {url}\n"
                        f"• Detected Type: Photo Album / Multi-Image Post (Sequence .ZIP Mode)\n"
                        f"• Total Media Items Found: {len(found_urls)} files ready in sequence (0001 -> {len(found_urls):04d})\n"
                        f"• Status: Ready to download & pack into ZIP!"
                    )
                    self.scanned_info = {"type": "gallery", "url": url, "count": len(found_urls), "direct_urls": found_urls}
                    self.set_scan_details(summary_text)
                    self.log(f"Scan Complete: {len(found_urls)} photos/items found on {domain}!", "DONE")
                else:
                    err_hint = proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else "Facebook blocked unauthenticated access."
                    summary_text = (
                        f"• Platform / Site: {domain}\n"
                        f"• Total Media Items Found: 0\n"
                        f"• Reason: {err_hint}\n"
                        f"• Fix: Go to Tab 2 ('Login & Session Manager'), select your logged-in browser (e.g. Chrome/Edge), click 'Save Cookie Settings', and Scan again!"
                    )
                    self.scanned_info = {"type": "gallery", "url": url, "count": 0}
                    self.set_scan_details(summary_text)
                    self.log(f"Scan finished with 0 items found ({err_hint})", "FAILED")
            else:
                if not yt_dlp:
                    raise RuntimeError("yt-dlp module is not installed.")
                self.log("Fetching video/audio metadata & formats via yt-dlp...", "PROGRESS")
                self.set_progress(45)

                opts = self._get_ytdlp_base_opts()
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(url, download=False)

                title = info.get("title", "Unknown Title")
                uploader = info.get("uploader") or info.get("channel") or "Unknown Creator"
                duration = info.get("duration")
                dur_str = f"{int(duration // 60)}m {int(duration % 60)}s" if duration else "Unknown / Live"
                formats = info.get("formats", [])
                heights = sorted({f.get("height") for f in formats if f.get("height")}, reverse=True)
                qual_str = ", ".join(f"{h}p" for h in heights) if heights else "Standard Auto"
                is_playlist = "entries" in info
                entry_count = len(list(info["entries"])) if is_playlist else 1

                summary_text = (
                    f"• Platform / Site: {domain}  |  Creator: {uploader}\n"
                    f"• Title: {title}\n"
                    f"• Type: {'Playlist / Multi-Video (' + str(entry_count) + ' items)' if is_playlist else 'Single Video / Audio'}  |  Duration: {dur_str}\n"
                    f"• Available Qualities: {qual_str}\n"
                    f"• Status: Ready to download! Click '2. Start Download Now'."
                )
                self.scanned_info = {"type": "video", "url": url, "title": title}
                self.set_scan_details(summary_text)
                self.set_progress(100)
                self.log(f"Scan Complete: '{title}' ({qual_str})", "DONE")

        except Exception as e:
            err_msg = str(e)
            self.set_scan_details(
                f"• Platform / Site: {domain}\n"
                f"• Scan Status: Could not extract full metadata.\n"
                f"• Reason: {err_msg}\n"
                f"• Tip: If this is a private post/video, select your logged-in browser in Tab 2, or click '2. Start Download Now' to try direct fallback."
            )
            self.log(f"Scan failed: {err_msg}", "FAILED")
        finally:
            self.is_busy = False
            self.set_status("READY", "READY")

    def stop_task(self):
        self.cancel_flag = True
        self.log("Stop requested by user. Halting current operation...", "FAILED")

    def start_download(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("Missing URL", "Please paste a valid link first.")
            return
        if self.is_busy:
            return

        self._save_config()
        os.makedirs(self.download_dir.get(), exist_ok=True)

        self.is_busy = True
        self.cancel_flag = False
        self.set_status("DOWNLOADING", "WORKING")
        self.set_progress(0)

        threading.Thread(target=self._dispatch_download_worker, args=(url,), daemon=True).start()

    def _dispatch_download_worker(self, raw_url: str):
        url = self._resolve_share_url(raw_url)
        is_gallery = self._is_gallery_url(url)
        if is_gallery:
            self._download_gallery_zip_worker(url)
        else:
            self._download_video_worker(url)

    def _yt_progress_hook(self, d):
        if self.cancel_flag:
            raise RuntimeError("Download cancelled by user.")
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes", 0)
            if total > 0:
                self.set_progress((downloaded / total) * 100.0)
        elif d["status"] == "finished":
            self.set_progress(100.0)
            fname = os.path.basename(d.get("filename", "Media_File"))
            self.log(f"File downloaded & saved: {fname}", "DONE")

    def _build_format_selector(self, has_ffmpeg: bool) -> str:
        q = self.quality_var.get()
        if "Audio Only" in q:
            return "bestaudio[ext=m4a]/bestaudio/best"
        if not has_ffmpeg or "No-FFmpeg Safe" in q:
            if "1080p" in q:
                return "best[height<=1080][ext=mp4]/best[ext=mp4]/best"
            if "720p" in q:
                return "best[height<=720][ext=mp4]/best[ext=mp4]/best"
            if "480p" in q:
                return "best[height<=480][ext=mp4]/best[ext=mp4]/best"
            if "360p" in q:
                return "best[height<=360][ext=mp4]/best[ext=mp4]/best"
            return "best[ext=mp4]/best"
        else:
            if "1080p" in q:
                return "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best"
            if "720p" in q:
                return "bestvideo[height<=720]+bestaudio/best[height<=720]/best"
            if "480p" in q:
                return "bestvideo[height<=480]+bestaudio/best[height<=480]/best"
            if "360p" in q:
                return "bestvideo[height<=360]+bestaudio/best[height<=360]/best"
            return "bestvideo+bestaudio/best"

    def _download_video_worker(self, url: str):
        done_list = []
        failed_list = []
        out_dir = self.download_dir.get()
        saved_filepath = ""

        try:
            if not yt_dlp:
                raise RuntimeError("yt-dlp module is missing.")
            has_ffmpeg = bool(shutil.which("ffmpeg"))
            fmt = self._build_format_selector(has_ffmpeg)

            self.log(f"Downloading Video/Audio in progress (Format: {fmt})...", "PROGRESS")

            def _capture_hook(d):
                nonlocal saved_filepath
                self._yt_progress_hook(d)
                if d["status"] == "finished":
                    saved_filepath = d.get("filename", "")

            opts = self._get_ytdlp_base_opts()
            opts.update({
                "format": fmt,
                "outtmpl": os.path.join(out_dir, "%(title).120s [%(id)s].%(ext)s"),
                "progress_hooks": [_capture_hook],
                "retries": 5,
                "fragment_retries": 5,
            })
            if has_ffmpeg and "Audio Only" not in self.quality_var.get():
                opts["merge_output_format"] = "mp4"

            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get("title", "Video/Audio File") if info else "Media File"

            final_name = os.path.basename(saved_filepath) if saved_filepath else title
            done_list.append(f"Media Downloaded: {final_name}")
            done_list.append(f"Quality Applied: {self.quality_var.get()}")
            self.log(f"COMPLETED: {final_name}", "DONE")

        except Exception as e:
            err_msg = str(e)
            failed_list.append(f"Video/Audio Download Failed: {err_msg}")
            self.log(f"FAILED: {err_msg}", "FAILED")
        finally:
            self.is_busy = False
            self.set_status("READY", "READY")
            self.show_summary_popup(
                title="Download Summary Report",
                done_items=done_list,
                failed_items=failed_list,
                extra_note=f"Save Folder: {out_dir}",
            )

    def _download_gallery_zip_worker(self, url: str):
        temp_dir = APP_DIR / f"temp_album_{int(time.time())}"
        temp_dir.mkdir(parents=True, exist_ok=True)
        done_list = []
        failed_list = []
        out_dir = self.download_dir.get()
        zip_path_str = ""

        try:
            self.log("Starting Sequence Photo Album extraction...", "PROGRESS")
            self.set_progress(15)

            cmd = [
                sys.executable,
                "-m",
                "gallery_dl",
                "--directory",
                str(temp_dir),
                "--filename",
                "{num:>04}_{filename}.{extension}",
            ]

            c_file = self.custom_cookie_file.get().strip()
            c_browser = self.cookie_browser_var.get().strip()
            if c_file and os.path.isfile(c_file):
                cmd.extend(["--cookies", c_file])
            elif c_browser and c_browser != "None":
                cmd.extend(["--cookies-from-browser", c_browser])

            cmd.append(url)

            startupinfo = None
            if os.name == "nt":
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                startupinfo=startupinfo,
            )

            count = 0
            for line in proc.stdout:
                if self.cancel_flag:
                    proc.terminate()
                    raise RuntimeError("Album download cancelled by user.")
                clean = line.strip()
                if clean:
                    count += 1
                    self.set_progress(min(85.0, 15.0 + count * 2.5))
                    self.log(f"Downloading Photo [{count}]: {os.path.basename(clean)}", "PROGRESS")

            stderr_out = proc.stderr.read().strip()
            proc.wait()

            files = sorted([p for p in temp_dir.rglob("*") if p.is_file()])

            # Deep Facebook HTML fallback if gallery-dl couldn't extract files
            if not files and "facebook.com" in url.lower():
                self.log("Using Deep Facebook HTML Album Fallback downloader...", "PROGRESS")
                fb_img_urls = self._deep_extract_facebook_images(url)
                sess = self._build_authenticated_session()
                for idx, img_u in enumerate(fb_img_urls, start=1):
                    if self.cancel_flag:
                        raise RuntimeError("Album download cancelled by user.")
                    try:
                        r = sess.get(img_u, timeout=20)
                        if r.status_code == 200 and len(r.content) > 2000:
                            ext = ".png" if ".png" in img_u.lower() else ".jpg"
                            out_f = temp_dir / f"{idx:04d}_fb{ext}"
                            out_f.write_bytes(r.content)
                            self.set_progress(min(85.0, 25.0 + (idx / max(1, len(fb_img_urls))) * 60.0))
                            self.log(f"Downloaded FB Photo [{idx}/{len(fb_img_urls)}]", "PROGRESS")
                    except Exception as img_err:
                        failed_list.append(f"Photo #{idx} skipped: {img_err}")

                files = sorted([p for p in temp_dir.rglob("*") if p.is_file()])

            if not files:
                if stderr_out:
                    for err_line in stderr_out.splitlines():
                        if "error" in err_line.lower():
                            failed_list.append(err_line.strip())
                raise RuntimeError("Koi bhi photo download nahi ho payi. Tab 2 ('Login & Session Manager') mein apna logged-in browser (Chrome/Edge) select karke Save karein, ya browser se post ka direct URL copy karein.")

            domain = urlparse(url).netloc.replace("www.", "").split(".")[0] or "album"
            zip_name = f"{domain}_sequence_{time.strftime('%Y%m%d_%H%M%S')}.zip"
            zip_path = Path(out_dir) / zip_name
            zip_path_str = str(zip_path)

            self.log(f"Packing {len(files)} original-quality photos into {zip_name}...", "PROGRESS")
            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_STORED) as zf:
                for idx, file_path in enumerate(files, start=1):
                    ext = file_path.suffix.lower() or ".jpg"
                    seq_name = f"{idx:04d}{ext}"
                    zf.write(file_path, arcname=seq_name)

            self.set_progress(100)
            done_list.append(f"Total {len(files)} Photos Sequence mein download hue (0001 -> {len(files):04d})")
            done_list.append(f"ZIP File Created: {zip_name}")
            self.log(f"COMPLETED: {len(files)} photos packed into {zip_name}", "DONE")

        except Exception as e:
            err_msg = str(e)
            if err_msg not in failed_list:
                failed_list.append(err_msg)
            self.log(f"FAILED: {err_msg}", "FAILED")
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)
            self.is_busy = False
            self.set_status("READY", "READY")
            self.show_summary_popup(
                title="Album & ZIP Summary Report",
                done_items=done_list,
                failed_items=failed_list,
                extra_note=f"ZIP Location: {zip_path_str if zip_path_str else out_dir}",
            )

# ==============================================================================
# 4. ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = UniversalMediaDownloaderProV16(root)
    root.mainloop()
