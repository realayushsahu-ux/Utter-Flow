@echo off
cd /d "%~dp0"
python -c "import PySide6, faster_whisper, sounddevice, keyboard" 2>nul || (
  echo Installing Utter's packages, one time only...
  python -m pip install -r requirements.txt
)
start "" pythonw -m utter
