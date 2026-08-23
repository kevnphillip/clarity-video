#!/usr/bin/env python3
"""Cross-platform desktop GUI for the Clarity Video FFmpeg converter."""

import os
import re
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from clarity_engine import (
    build_ffmpeg_command,
    create_output_path,
    dependencies_available,
    export_directory,
    probe_video,
)


APP_DIR = Path(__file__).resolve().parent
EXPORT_DIR = export_directory(create=False)


def resource_path(relative_path: str) -> Path:
    bundle_root = Path(getattr(sys, "_MEIPASS", APP_DIR))
    return bundle_root / relative_path


class ClarityApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Clarity Video")
        self.geometry("720x610")
        self.minsize(660, 560)
        self.configure(bg="#111318")
        try:
            self._brand_icon = tk.PhotoImage(
                file=str(resource_path("assets/clarity-icon-1024.png"))
            )
            self.iconphoto(True, self._brand_icon)
        except tk.TclError:
            self._brand_icon = None

        self.input_path = tk.StringVar()
        self.profile = tk.StringVar(value="whatsapp-safe")
        self.status = tk.StringVar(value="Choose a 4K or HD video to begin.")
        self.process = None
        self.duration = 0.0
        self.running = False

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._close)

    def _build_ui(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background="#111318")
        style.configure("Card.TFrame", background="#1b1e25")
        style.configure("TLabel", background="#111318", foreground="#e8eaf0")
        style.configure("Title.TLabel", font=("Helvetica", 24, "bold"))
        style.configure("Sub.TLabel", foreground="#aeb4c0", font=("Helvetica", 12))
        style.configure("Card.TLabel", background="#1b1e25", foreground="#e8eaf0")
        style.configure("TRadiobutton", background="#1b1e25", foreground="#e8eaf0")
        style.map("TRadiobutton", background=[("active", "#1b1e25")])
        style.configure("Accent.TButton", font=("Helvetica", 12, "bold"), padding=10)
        style.configure("Horizontal.TProgressbar", troughcolor="#292d36", background="#7c83ff")

        root = ttk.Frame(self, padding=24)
        root.pack(fill="both", expand=True)

        ttk.Label(root, text="Clarity Video", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            root,
            text="Prepare iPhone, camera, H.264 and HEVC videos for WhatsApp or Instagram.",
            style="Sub.TLabel",
        ).pack(anchor="w", pady=(4, 20))

        source = ttk.Frame(root, style="Card.TFrame", padding=16)
        source.pack(fill="x")
        ttk.Label(source, text="SOURCE VIDEO", style="Card.TLabel").pack(anchor="w")
        path_row = ttk.Frame(source, style="Card.TFrame")
        path_row.pack(fill="x", pady=(10, 0))
        self.path_entry = ttk.Entry(path_row, textvariable=self.input_path)
        self.path_entry.pack(side="left", fill="x", expand=True)
        ttk.Button(path_row, text="Choose Video…", command=self.choose_video).pack(side="left", padx=(10, 0))

        settings = ttk.Frame(root, style="Card.TFrame", padding=16)
        settings.pack(fill="x", pady=14)
        ttk.Label(settings, text="EXPORT PROFILE", style="Card.TLabel").pack(anchor="w")
        ttk.Radiobutton(
            settings,
            text="WhatsApp Safe HD — 720p, controlled bitrate (recommended)",
            variable=self.profile,
            value="whatsapp-safe",
        ).pack(anchor="w", pady=(8, 3))
        ttk.Radiobutton(
            settings,
            text="WhatsApp Maximum — 1080p, higher-detail master",
            variable=self.profile,
            value="whatsapp-max",
        ).pack(anchor="w", pady=3)
        ttk.Radiobutton(
            settings,
            text="Instagram Story / Reel — 1080p detail",
            variable=self.profile,
            value="instagram",
        ).pack(anchor="w", pady=3)

        self.progress = ttk.Progressbar(root, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(4, 8))
        ttk.Label(root, textvariable=self.status, style="Sub.TLabel").pack(anchor="w")

        buttons = ttk.Frame(root)
        buttons.pack(fill="x", pady=14)
        self.convert_button = ttk.Button(buttons, text="Convert Video", style="Accent.TButton", command=self.start_conversion)
        self.convert_button.pack(side="left")
        self.cancel_button = ttk.Button(buttons, text="Cancel", command=self.cancel_conversion, state="disabled")
        self.cancel_button.pack(side="left", padx=10)
        ttk.Button(buttons, text="Open Export Folder", command=self.open_exports).pack(side="right")

        log_card = ttk.Frame(root, style="Card.TFrame", padding=12)
        log_card.pack(fill="both", expand=True)
        ttk.Label(log_card, text="CONVERSION LOG", style="Card.TLabel").pack(anchor="w", pady=(0, 7))
        self.log = tk.Text(
            log_card,
            height=10,
            bg="#101217",
            fg="#cbd0dc",
            insertbackground="white",
            relief="flat",
            wrap="word",
            font=("Menlo", 10),
        )
        self.log.pack(fill="both", expand=True)
        self.log.configure(state="disabled")

    def choose_video(self):
        path = filedialog.askopenfilename(
            title="Choose an original video",
            filetypes=[("Video files", "*.mov *.mp4 *.m4v *.mkv *.avi *.hevc"), ("All files", "*.*")],
        )
        if path:
            self.input_path.set(path)
            self.status.set("Ready to convert. WhatsApp Safe HD is recommended for Status.")

    def _append_log(self, line):
        self.log.configure(state="normal")
        self.log.insert("end", line)
        self.log.see("end")
        self.log.configure(state="disabled")

    @staticmethod
    def _seconds(time_text):
        hours, minutes, seconds = time_text.split(":")
        return int(hours) * 3600 + int(minutes) * 60 + float(seconds)

    def start_conversion(self):
        path = self.input_path.get().strip()
        if not path or not Path(path).is_file():
            messagebox.showerror("Video not found", "Choose the real video file first.")
            return
        if not dependencies_available():
            messagebox.showerror(
                "FFmpeg not found",
                "Install FFmpeg and ensure ffmpeg and ffprobe are available in PATH, then reopen Clarity.",
            )
            return
        if self.running:
            return

        self.running = True
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        try:
            metadata = probe_video(path)
            self.duration = metadata["duration"]
            self._append_log(
                f"Source: {metadata['width']}x{metadata['height']}, "
                f"codec: {metadata['codec']}, transfer: {metadata['color_transfer']}\n"
            )
        except (subprocess.SubprocessError, ValueError, OSError) as exc:
            messagebox.showerror("Cannot read video", str(exc))
            self.running = False
            return
        self.progress["value"] = 0
        self.status.set("Converting… 4K footage may take several minutes.")
        self.convert_button.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        threading.Thread(
            target=self._run_conversion,
            args=(path, metadata["color_transfer"]),
            daemon=True,
        ).start()

    def _run_conversion(self, path, color_transfer):
        output_path = create_output_path(path, self.profile.get())
        command = build_ffmpeg_command(
            path, str(output_path), self.profile.get(), color_transfer
        )
        try:
            self.process = subprocess.Popen(
                command,
                cwd=str(APP_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            assert self.process.stdout is not None
            for line in self.process.stdout:
                self.after(0, self._append_log, line)
                match = re.search(r"time=(\d{2}:\d{2}:\d{2}(?:\.\d+)?)", line)
                if match and self.duration > 0:
                    percent = min(99.0, self._seconds(match.group(1)) / self.duration * 100)
                    self.after(0, self.progress.configure, {"value": percent})
            code = self.process.wait()
            self.after(0, self._finished, code, str(output_path))
        except Exception as exc:  # Present launch/runtime errors inside the GUI.
            self.after(0, self._failed_to_start, str(exc))

    def _finished(self, code, output_path):
        self.running = False
        self.process = None
        self.convert_button.configure(state="normal")
        self.cancel_button.configure(state="disabled")
        if code == 0:
            self.progress["value"] = 100
            self.status.set("Finished. Your optimized video is ready.")
            self._append_log(f"\nFinished: {output_path}\n")
            messagebox.showinfo("Conversion complete", f"Saved as:\n{output_path}")
        elif code < 0:
            self.status.set("Conversion cancelled.")
        else:
            self.status.set("Conversion failed. Read the conversion log below.")
            messagebox.showerror("Conversion failed", "The video could not be converted. Copy the bottom of the log if you need help.")

    def _failed_to_start(self, error):
        self.running = False
        self.process = None
        self.convert_button.configure(state="normal")
        self.cancel_button.configure(state="disabled")
        self.status.set("Could not start the converter.")
        messagebox.showerror("Could not start", error)

    def cancel_conversion(self):
        if self.process and self.process.poll() is None:
            self.status.set("Cancelling…")
            self.process.terminate()

    def open_exports(self):
        EXPORT_DIR.mkdir(parents=True, exist_ok=True)
        if sys.platform == "darwin":
            subprocess.run(["open", str(EXPORT_DIR)], check=False)
        elif os.name == "nt":
            os.startfile(str(EXPORT_DIR))
        else:
            subprocess.run(["xdg-open", str(EXPORT_DIR)], check=False)

    def _close(self):
        if self.running and not messagebox.askyesno("Conversion running", "Cancel the conversion and close?"):
            return
        if self.process and self.process.poll() is None:
            self.process.terminate()
        self.destroy()


if __name__ == "__main__":
    ClarityApp().mainloop()
