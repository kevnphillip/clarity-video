@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python 3 was not found. Install Python and enable Add Python to PATH.
  pause
  exit /b 1
)
python -c "import tkinter" >nul 2>nul
if errorlevel 1 (
  echo Tkinter is missing. Reinstall Python from python.org with Tcl/Tk enabled.
  pause
  exit /b 1
)
python clarity_gui.py
if errorlevel 1 pause
