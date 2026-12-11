from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BAT = ROOT / "Build Utter.exe.bat"


def _text():
    return BAT.read_text(encoding="utf-8")


def test_build_script_builds_the_folder_the_installer_packs():
    text = _text()
    # installer.iss packs dist\Utter\*, so the PyInstaller name must stay "Utter" (one-folder build).
    assert "--name Utter" in text
    assert "--onefile" not in text
    assert "--windowed" in text
    assert "run_utter.py" in text
    assert (ROOT / "run_utter.py").exists()


def test_build_script_bundles_whisper_and_icon():
    text = _text()
    assert "--collect-all faster_whisper" in text
    assert "--collect-all ctranslate2" in text
    assert (ROOT / "utter" / "ui" / "icon.ico").exists()
    assert "--icon utter\\ui\\icon.ico" in text


def test_build_script_excludes_unused_heavy_libraries():
    # A torch install in the same Python used to be dragged in and broke the build on long paths.
    text = _text()
    for mod in ("torch", "transformers", "tensorflow"):
        assert f"--exclude-module {mod}" in text


def test_build_script_reports_failure_honestly():
    text = _text()
    assert 'rmdir /s /q "dist\\Utter"' in text
    assert 'if exist "dist\\Utter\\Utter.exe"' in text
    assert "Build FAILED" in text
    # labels break in batch files saved with LF endings (e.g. a GitHub zip download)
    assert "goto" not in text.lower()
