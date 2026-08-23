# Clarity Video

Clarity Video prepares high-resolution videos for WhatsApp Status and Instagram while minimizing unnecessary quality loss during platform recompression.

![Clarity Video icon](assets/clarity-icon-1024.png)

It accepts common H.264 and HEVC sources, including 4K video, detects HDR transfer metadata, converts HDR to compatible SDR/BT.709, and exports H.264/AAC MP4 files.

## Validated export profiles

| Profile | Output | Purpose |
| --- | --- | --- |
| WhatsApp Safe HD | 720 × 1280, 30 fps, max 4.2 Mbps | Recommended Status profile; survived WhatsApp recompression best in visual testing. |
| WhatsApp Maximum | 1080 × 1920, 30 fps, max 8 Mbps | Higher-resolution WhatsApp comparison master. |
| Instagram Story / Reel | 1080 × 1920, 30 fps, max 12 Mbps | High-detail Instagram master. |

WhatsApp and Instagram still control their server-side compression. Clarity provides a clean, compatible master; it does not bypass either platform.

## Technology

- Python 3.9+
- Tkinter desktop GUI
- FFmpeg and FFprobe
- x264 H.264 encoding
- PyInstaller for optional standalone builds

The same Python conversion engine is used on macOS, Windows and Linux.

## macOS setup

```bash
brew install ffmpeg python-tk
chmod +x run-macos.command
./run-macos.command
```

You can also double-click `run-macos.command` in Finder. If macOS blocks the first launch, Control-click it and choose **Open**.

## Windows setup

1. Install Python 3 from python.org and enable **Add Python to PATH**.
2. Install FFmpeg and add its `bin` folder to PATH.
3. Double-click `run-windows.bat`.

Verify dependencies in Command Prompt:

```bat
python --version
ffmpeg -version
ffprobe -version
```

## Linux setup

On Ubuntu or Debian:

```bash
sudo apt update
sudo apt install python3 python3-tk ffmpeg
chmod +x run-linux.sh
./run-linux.sh
```

## Export location

Completed files are written to `Documents/Clarity/Exports`. The original file is never overwritten.

## Build a standalone desktop application

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-build.txt
python build_desktop.py
```

On Windows, activate with `.venv\Scripts\activate` and use `python` instead of `python3`. Build on each target operating system; PyInstaller does not cross-compile Windows executables from macOS.

Build output is placed in `dist/`. FFmpeg remains an external runtime dependency in the current release.

## Development

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q clarity_engine.py clarity_gui.py
```

## GitHub upload

Create an empty GitHub repository named `clarity-video`, then run inside this folder:

```bash
git init
git add .
git commit -m "Initial cross-platform Clarity Video release"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/clarity-video.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username. Do not commit exported user videos or FFmpeg binaries.

## License

The project source is released under the MIT License. FFmpeg and x264 are separate projects with their own licensing terms; review those terms before distributing bundled binaries.
