@echo off
rem Opens Utter. If it is already running, this just brings its window to the front.
cd /d "%~dp0"
if exist "%LOCALAPPDATA%\Programs\Utter\_internal\base_library.zip" (
  start "" "%LOCALAPPDATA%\Programs\Utter\Utter.exe"
  exit /b
)
python -c "import PySide6, faster_whisper, sounddevice, keyboard" 2>nul || (
  echo Installing Utter's packages, one time only...
  python -m pip install -r requirements.txt
)
start "" pythonw "%~dp0run_utter.py"
