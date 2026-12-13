"""History "Show original": the raw transcript can be expanded next to the cleaned text."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace

from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QWidget

from utter.store import History
from utter.ui.main_window import HomePage, show_original


def _bare_page():
    """A HomePage shell (no stats/banner) just to build history cards."""
    page = HomePage.__new__(HomePage)
    QWidget.__init__(page)
    page.app = SimpleNamespace(history=None)
    return page


def test_show_original_only_when_different():
    assert show_original("um so the meeting is at five", "The meeting is at 5.")
    assert not show_original("", "Hello there.")
    assert not show_original("  Hello there. ", "Hello there.")
    assert not show_original(None, "Hello there.")


def test_recent_returns_raw_and_search_matches_it():
    h = History()
    h.clear()
    h.add("Notepad", "dictate", "uh lets ship it on friday", "Let's ship it on Friday.", 2.0)
    rows = h.recent(10)
    assert rows[0][3:] == ("Let's ship it on Friday.", "uh lets ship it on friday")
    assert len(h.recent(10, "lets ship")) == 1
    h.clear()


def test_search_treats_percent_and_underscore_literally():
    h = History()
    h.clear()
    h.add("Notepad", "dictate", "", "Sales are up 50% this week.", 2.0)
    h.add("Notepad", "dictate", "", "Sales are up 500 this week.", 2.0)
    h.add("Notepad", "dictate", "", "Open demo_notes.txt please.", 2.0)
    h.add("Notepad", "dictate", "", "Open demo notes please!", 2.0)
    assert [r[3] for r in h.recent(10, "50%")] == ["Sales are up 50% this week."]
    assert [r[3] for r in h.recent(10, "demo_notes")] == ["Open demo_notes.txt please."]
    assert [r[3] for r in h.recent(10, "please!")] == ["Open demo notes please!"]
    assert len(h.recent(10, "_")) == 1
    h.clear()


def test_item_toggle_shows_and_hides_original():
    QApplication.instance() or QApplication([])
    card = _bare_page()._item(1, 1.7e9, "Notepad", "Let's ship it on Friday.", "uh lets ship it on friday")
    toggle = next(b for b in card.findChildren(QPushButton) if b.text() == "Show original")
    orig = next(lb for lb in card.findChildren(QLabel) if lb.text().startswith("Original:"))
    assert orig.isHidden()
    toggle.click()
    assert not orig.isHidden() and toggle.text() == "Hide original"
    toggle.click()
    assert orig.isHidden() and toggle.text() == "Show original"


def test_item_without_raw_has_no_toggle():
    QApplication.instance() or QApplication([])
    card = _bare_page()._item(1, 1.7e9, "Notepad", "Hello there.", "")
    assert not any(b.text() == "Show original" for b in card.findChildren(QPushButton))
