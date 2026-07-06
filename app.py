"""
YouTube Downloader - Paste a link, download in highest quality.
Uses yt-dlp for reliable downloads.
"""

import os
import re
import shutil
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

try:
    import yt_dlp
except ImportError:
    print("Please install yt-dlp: py -3 -m pip install -r requirements.txt")
    try:
        _root = tk.Tk()
        _root.withdraw()
        messagebox.showerror(
            "Missing yt-dlp",
            "Install dependencies, then run again:\n\n"
            "py -3 -m pip install -r requirements.txt",
        )
    except Exception:
        pass
    raise SystemExit(1) from None


def get_ffmpeg_path() -> str | None:
    """Find ffmpeg: bundled next to the exe (PyInstaller build) or on PATH."""
    if getattr(sys, "frozen", False):
        bundled = os.path.join(sys._MEIPASS, "ffmpeg.exe")
        if os.path.isfile(bundled):
            return bundled
    return shutil.which("ffmpeg")


def ffmpeg_on_path() -> bool:
    return get_ffmpeg_path() is not None


def is_youtube_url(text: str) -> bool:
    """Accept standard YouTube URLs and short sharing links."""
    patterns = [
        r"https?://(www\.)?youtube\.com/watch\?v=[\w-]+",
        r"https?://youtu\.be/[\w-]+",
        r"https?://(www\.)?youtube\.com/shorts/[\w-]+",
        r"https?://(www\.)?youtube\.com/embed/[\w-]+",
    ]
    text = (text or "").strip()
    return any(re.match(p, text) for p in patterns)


def download_video(url: str, output_dir: str, log_callback, audio_only: bool = False):
    """
    Download at best quality using yt-dlp.
    Video mode prefers H.264 + AAC so the file works in Camtasia and other editors.
    Audio mode grabs the best audio stream and converts it to MP3.
    """
    output_template = os.path.join(output_dir, "%(title)s.%(ext)s")

    ydl_opts = {
        "outtmpl": output_template,
        "quiet": False,
        "no_warnings": False,
        "logger": _Logger(log_callback),
        "progress_hooks": [_make_progress_hook(log_callback)],
    }
    if audio_only:
        ydl_opts["format"] = "bestaudio/best"
        ydl_opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "0",  # best VBR quality
            }
        ]
    else:
        # Prefer H.264 video + AAC audio for editor compatibility (Camtasia, etc.)
        # YouTube has H.264 up to 1080p; higher res uses VP9/AV1 which many editors reject
        ydl_opts["format"] = "bestvideo[vcodec^=avc]+bestaudio[acodec^=mp4a]/bestvideo[height<=1080]+bestaudio/best[height<=1080]"
        ydl_opts["merge_output_format"] = "mp4"
    ffmpeg_path = get_ffmpeg_path()
    if ffmpeg_path:
        ydl_opts["ffmpeg_location"] = ffmpeg_path

    try:
        if audio_only:
            log_callback("Audio only: downloading best audio and converting to MP3.\n")
        else:
            log_callback("Using H.264 + AAC for Camtasia/editor compatibility.\n")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        log_callback("\n✓ Download finished.\n")
    except Exception as e:
        log_callback(f"\n✗ Error: {e}\n")


class _Logger:
    """Forward yt-dlp log messages to our callback."""

    def __init__(self, callback):
        self._callback = callback

    def debug(self, msg):
        if msg.startswith("[download]") or "has already been downloaded" in msg:
            self._callback(msg.strip() + "\n")

    def info(self, msg):
        self._callback(msg.strip() + "\n")

    def warning(self, msg):
        self._callback(f"Warning: {msg}\n")

    def error(self, msg):
        self._callback(f"Error: {msg}\n")


def _make_progress_hook(log_callback):
    def hook(d):
        if d.get("status") == "downloading":
            pct = d.get("_percent_str", "?")
            speed = d.get("_speed_str", "?")
            eta = d.get("_eta_str", "?")
            log_callback(f"  {pct} at {speed} ETA {eta}\n")
        elif d.get("status") == "finished":
            log_callback("  Processing...\n")
    return hook


def run_app():
    root = tk.Tk()
    root.title("YouTube Downloader")
    root.geometry("640x420")
    root.minsize(480, 320)

    # Style
    font_url = ("Segoe UI", 11)
    font_btn = ("Segoe UI", 10)

    main = ttk.Frame(root, padding=12)
    main.pack(fill=tk.BOTH, expand=True)

    ttk.Label(main, text="YouTube link", font=font_url).pack(anchor=tk.W)
    url_var = tk.StringVar()
    url_entry = ttk.Entry(main, textvariable=url_var, font=font_url)
    url_entry.pack(fill=tk.X, pady=(4, 8))
    url_entry.focus()

    path_var = tk.StringVar(value=os.path.expanduser("~/Downloads"))

    def choose_folder():
        folder = filedialog.askdirectory(initialdir=path_var.get(), title="Save to folder")
        if folder:
            path_var.set(folder)

    row = ttk.Frame(main)
    row.pack(fill=tk.X, pady=(0, 8))
    ttk.Label(row, text="Save to:", font=font_btn).pack(side=tk.LEFT, padx=(0, 6))
    ttk.Entry(row, textvariable=path_var, font=font_btn).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
    ttk.Button(row, text="Browse…", command=choose_folder).pack(side=tk.LEFT)

    mode_var = tk.StringVar(value="video")
    mode_row = ttk.Frame(main)
    mode_row.pack(fill=tk.X, pady=(0, 8))
    ttk.Label(mode_row, text="Download:", font=font_btn).pack(side=tk.LEFT, padx=(0, 6))
    ttk.Radiobutton(mode_row, text="Video (MP4)", variable=mode_var, value="video").pack(side=tk.LEFT, padx=(0, 12))
    ttk.Radiobutton(mode_row, text="Audio only (MP3)", variable=mode_var, value="audio").pack(side=tk.LEFT)

    log_text = scrolledtext.ScrolledText(main, height=12, font=("Consolas", 9), state=tk.DISABLED)
    log_text.pack(fill=tk.BOTH, expand=True, pady=(8, 8))

    def log(msg):
        log_text.config(state=tk.NORMAL)
        log_text.insert(tk.END, msg)
        log_text.see(tk.END)
        log_text.config(state=tk.DISABLED)

    def start_download():
        url = url_var.get().strip()
        if not url:
            messagebox.showwarning("No URL", "Paste a YouTube link first.")
            return
        if not is_youtube_url(url):
            messagebox.showwarning("Invalid URL", "That doesn't look like a valid YouTube link.")
            return
        out_dir = path_var.get().strip() or os.path.expanduser("~/Downloads")
        if not os.path.isdir(out_dir):
            messagebox.showerror("Invalid folder", "Please choose an existing folder.")
            return
        if not ffmpeg_on_path():
            messagebox.showerror(
                "FFmpeg not found",
                "This app merges separate video and audio with FFmpeg.\n\n"
                "Install FFmpeg, then fully quit and reopen this app "
                "(Windows refreshes PATH for new processes).\n\n"
                "Example (elevated PowerShell):\n"
                "  winget install --id Gyan.FFmpeg",
            )
            return

        audio_only = mode_var.get() == "audio"
        log(f"\nDownloading ({'audio only' if audio_only else 'video'}): {url}\n")
        btn_download.config(state=tk.DISABLED)

        def run():
            try:
                download_video(url, out_dir, log, audio_only=audio_only)
            finally:
                root.after(0, lambda: btn_download.config(state=tk.NORMAL))

        threading.Thread(target=run, daemon=True).start()

    btn_download = ttk.Button(main, text="Download (highest quality)", command=start_download)
    btn_download.pack(pady=(0, 4))

    root.mainloop()


if __name__ == "__main__":
    run_app()
