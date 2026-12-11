from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _text(name):
    return (ROOT / name).read_text(encoding="utf-8")


def test_contributing_uses_the_same_checks_as_ci():
    doc = _text("CONTRIBUTING.md")
    ci = _text(".github/workflows/tests.yml")
    for cmd in ("python -m pyflakes utter tools tests", "python -m pytest -q"):
        assert cmd in doc
        assert cmd in ci


def test_contributing_explains_the_privacy_hook():
    doc = _text("CONTRIBUTING.md")
    assert (ROOT / "tools" / "pre-commit").exists()
    assert r"tools\pre-commit" in doc
    assert "--no-verify" in doc


def test_readme_links_contributing():
    assert "CONTRIBUTING.md" in _text("README.md")
