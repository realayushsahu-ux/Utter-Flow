@echo off
rem Builds a stand-alone Utter.exe in the dist\Utter folder (no Python needed on the target PC).
rem Big libraries Utter never uses (torch, transformers, ...) are excluded: if they are installed
rem in the same Python, PyInstaller would otherwise pull them in and the build can fail on long paths.
cd /d "%~dp0"
python -m pip install -r requirements.txt pyinstaller
rem Remove the old build so a failed build is never reported as "Done".
if exist "dist\Utter" rmdir /s /q "dist\Utter"
python -m PyInstaller --noconfirm --clean --windowed --name Utter --icon utter\ui\icon.ico ^
  --collect-all faster_whisper --collect-all ctranslate2 ^
  --exclude-module torch --exclude-module transformers --exclude-module tensorflow ^
  --exclude-module matplotlib --exclude-module pandas --exclude-module scipy ^
  --add-data "utter\ui\icon.ico;utter\ui" run_utter.py
echo.
if exist "dist\Utter\Utter.exe" (echo Done: dist\Utter\Utter.exe) else (echo Build FAILED. Scroll up for the first error.)
pause
