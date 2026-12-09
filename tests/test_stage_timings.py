"""Per-stage timings (record, speech to text, AI cleanup, paste) and the Speed line in Settings."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace

from PySide6.QtWidgets import QApplication

from utter.timing import StageTimes


def test_empty_summary():
    t = StageTimes()
    assert t.average("stt") is None
    assert t.summary() == "No dictations yet this session."


def test_averages_and_summary():
    t = StageTimes()
    t.add("record", 4.0)
    t.add("record", 6.0)
    t.add("stt", 0.5)
    t.add("stt", 0.7)
    t.add("paste", 0.05)
    t.add("ai", None)          # no AI call -> not counted
    assert t.average("record") == 5.0
    assert abs(t.average("stt") - 0.6) < 1e-9
    assert t.average("ai") is None
    text = t.summary()
    assert "Recording 5.00 s" in text and "Speech to text 0.60 s" in text and "Paste 0.05 s" in text
    assert "AI cleanup" not in text
    assert text.endswith("(2 dictations)")


def test_ignores_bad_values_and_keeps_recent_only():
    t = StageTimes(keep=3)
    t.add("stt", -1)
    t.add("unknown", 1.0)
    assert t.average("stt") is None
    for v in (100, 1, 2, 3):
        t.add("stt", v)
    assert t.average("stt") == 2.0
    t.add("record", 12.34)
    assert "Recording 12.3 s" in t.summary()


def test_settings_page_shows_speed():
    QApplication.instance() or QApplication([])
    from utter.ui.main_window import SettingsPage
    page = SettingsPage(SimpleNamespace())
    assert page.speed.text() == "No dictations yet this session."
    timings = StageTimes()
    timings.add("stt", 0.4)
    page.app = SimpleNamespace(timings=timings)
    page.refresh_speed()
    assert "Speech to text 0.40 s" in page.speed.text()
