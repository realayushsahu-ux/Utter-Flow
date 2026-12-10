from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"


def test_ci_runs_same_checks_as_local():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "runs-on: windows-latest" in text
    assert "python -m pyflakes utter tools tests" in text
    assert "python -m pytest -q" in text
    assert "QT_QPA_PLATFORM: offscreen" in text


def test_ci_never_receives_secrets():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "secrets." not in text
    assert "contents: read" in text
