from pathlib import Path

from utter import config

ROOT = Path(__file__).resolve().parent.parent


def test_security_doc_names_the_real_data_files():
    text = (ROOT / "SECURITY.md").read_text(encoding="utf-8")
    for name in (config.SETTINGS_FILE.name, config.DB_FILE.name, "utter.log", "crash.log"):
        assert name in text
    assert r"%APPDATA%\Utter" in text


def test_readme_links_security_doc():
    assert "SECURITY.md" in (ROOT / "README.md").read_text(encoding="utf-8")
