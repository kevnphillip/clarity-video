"""Build Clarity Video for the current operating system with PyInstaller."""

import subprocess
import sys


def main() -> int:
    return subprocess.call([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--windowed", "--name", "Clarity Video", "clarity_gui.py",
    ])


if __name__ == "__main__":
    raise SystemExit(main())
