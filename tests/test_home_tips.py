"""Home "How to use" cards: show the current hotkeys, and stay hidden once dismissed."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace

from PySide6.QtWidgets import QApplication, QLabel

from utter.config import Settings, settings
from utter.store import History
from utter.ui.main_window import HomePage


def _page():
    QApplication.instance() or QApplication([])
    h = History()
    h.clear()
    page = HomePage(SimpleNamespace(history=h))
    page.refresh()
    return page


def _keys(page, key):
    lay = page.tip_keys[key]
    return [l.text() for i in range(lay.count()) for l in lay.itemAt(i).widget().findChildren(QLabel)]


def test_tips_show_current_hotkeys_and_dismiss_persists(monkeypatch):
    saved = []
    monkeypatch.setattr(settings, "s", Settings())
    monkeypatch.setattr(settings, "save", lambda: saved.append(settings.s.tips_dismissed))
    page = _page()
    assert page.tips.isVisibleTo(page)
    assert _keys(page, "hold") == ["Ctrl", "Win"]
    assert _keys(page, "handsfree") == ["Ctrl", "Win", "Space"]
    assert _keys(page, "command") == ["Ctrl", "Win", "Alt"]

    settings.s.hotkey = "ctrl+shift"
    page.refresh()
    assert _keys(page, "hold") == ["Ctrl", "Shift"]

    page._dismiss_tips()
    assert not page.tips.isVisibleTo(page)
    assert saved == [True]
    again = _page()
    assert not again.tips.isVisibleTo(again)
