@echo off
rem Builds a stand-alone Utter.exe in the dist\Utter folder (no Python needed on the target PC).
cd /d "%~dp0"
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm --windowed --name Utter --icon utter\ui\icon.ico ^
  --collect-all faster_whisper --collect-all ctranslate2 --collect-data sounddevice ^
  --add-data "utter\ui\icon.ico;utter\ui" run_utter.py
echo.
echo Done: dist\Utter\Utter.exe
pause
