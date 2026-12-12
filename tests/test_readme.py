from pathlib import Path

from utter.config import Settings

ROOT = Path(__file__).resolve().parent.parent


def _readme():
    return (ROOT / "README.md").read_text(encoding="utf-8")


def test_readme_shows_default_repaste_hotkey():
    combo = Settings().repaste_hotkey  # e.g. "alt+shift+z"
    pretty = " + ".join(k.capitalize() if len(k) > 1 else k.upper() for k in combo.split("+"))
    assert f"**{pretty}**" in _readme()

