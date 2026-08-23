#!/bin/bash
set -e

APP_DIR=$(cd "$(dirname "$0")" && pwd)
cd "$APP_DIR"

if ! command -v python3 >/dev/null 2>&1; then
  osascript -e 'display dialog "Python 3 is required to open Clarity 4K Converter." buttons {"OK"} default button "OK" with icon stop'
  exit 1
fi

if ! python3 -c 'import tkinter' >/dev/null 2>&1; then
  osascript -e 'display dialog "Python Tkinter is missing. Open Terminal and run: brew install python-tk" buttons {"OK"} default button "OK" with icon stop'
  exit 1
fi

exec python3 "$APP_DIR/clarity_gui.py"
