import re
from pathlib import Path

from utter import __version__

ROOT = Path(__file__).resolve().parent.parent
ISS = ROOT / "installer.iss"


def _text():
    return ISS.read_text(encoding="utf-8")


def test_installer_version_matches_app():
    m = re.search(r'#define AppVersion "([^"]+)"', _text())
    assert m and m.group(1) == __version__


def test_installer_packages_pyinstaller_output():
    text = _text()
    assert 'Source: "dist\\Utter\\*"' in text
    assert "recursesubdirs" in text
    assert (ROOT / "utter" / "ui" / "icon.ico").exists()
    assert "SetupIconFile=utter\\ui\\icon.ico" in text


def test_installer_is_per_user_and_cleans_startup_entry():
    text = _text()
    assert "PrivilegesRequired=lowest" in text
    # Same Run value name Utter's own setting writes, removed again on uninstall.
    assert "CurrentVersion\\Run" in text
    assert "'Utter'" in text and "RegDeleteValue" in text


def test_installer_keeps_user_data():
    # The uninstaller must never wipe settings or dictation history.
    text = _text().lower()
    assert "{userappdata}" not in text
    assert "%appdata%\\utter are kept" in text
