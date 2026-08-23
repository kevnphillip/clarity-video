"""Build Clarity Video for the current operating system with PyInstaller."""

import subprocess
import sys
from pathlib import Path


def main() -> int:
    icon_name = {
        "darwin": "clarity-icon.icns",
        "win32": "clarity-icon.ico",
    }.get(sys.platform, "clarity-icon-1024.png")
    icon_path = Path("assets") / icon_name
    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--windowed", "--name", "Clarity Video",
        "--icon", str(icon_path),
        "--add-data", f"assets{';' if sys.platform == 'win32' else ':'}assets",
        "clarity_gui.py",
    ]
    return subprocess.call(command)


if __name__ == "__main__":
    raise SystemExit(main())
