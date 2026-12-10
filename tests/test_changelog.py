from pathlib import Path

from utter import __version__

ROOT = Path(__file__).resolve().parent.parent


def test_changelog_mentions_current_version():
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{__version__}]" in text
