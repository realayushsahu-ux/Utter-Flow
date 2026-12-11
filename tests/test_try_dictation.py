"""Settings > Test dictation: a box to try Utter without switching apps."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace

from PySide6.QtWidgets import QApplication

from utter import app as app_mod
from utter.config import settings


def _page():
    qapp = QApplication.instance() or QApplication([])
    from utter.ui.main_window import SettingsPage
    page = SettingsPage(SimpleNamespace(history=None))
    return qapp, page


def _focus(qapp, page):
    page.show()
    page.activateWindow()
    page.try_box.setFocus()
    qapp.processEvents()


def test_box_ignores_dictation_without_cursor():
    _qapp, page = _page()
    assert page.take_dictation("Hello there.") is False
    assert page.try_box.toPlainText() == ""


def test_box_takes_dictation_and_joins_with_a_space():
    qapp, page = _page()
    _focus(qapp, page)
    assert page.try_box.hasFocus()
    assert page.take_dictation("Hello there.") is True
    assert page.take_dictation("Second line.") is True
    assert page.try_box.toPlainText() == "Hello there. Second line."
    assert page.take_dictation("") is False
    page.close()


def test_hint_names_the_push_to_talk_key(monkeypatch):
    _qapp, page = _page()
    monkeypatch.setattr(settings.s, "hotkey", "ctrl+alt")
    page._refresh_try_hint()
    assert "Ctrl" in page.try_box.placeholderText() and "Alt" in page.try_box.placeholderText()


class _Overlay:
    def __init__(self):
        self.states = []

    def set_state(self, *a):
        self.states.append(a)


def _controller(take: bool):
    c = app_mod.UtterApp.__new__(app_mod.UtterApp)
    c.busy = True
    c._last_paste = None
    c._last_text = ""
    c.overlay = _Overlay()
    c.timings = SimpleNamespace(add=lambda *a: None)
    c.history = SimpleNamespace(rows=[], add=lambda *a: c.history.rows.append(a))
    taken = []
    page = SimpleNamespace(take_dictation=lambda t: (taken.append(t), take)[1])
    c.window = SimpleNamespace(settings_page=page)
    return c, taken


def _result():
    return {"raw": "hello there", "final": "Hello there.", "seconds": 1.5, "mode": "dictate",
            "app": "Utter", "proc": "utter.exe"}


def test_done_types_into_test_box_instead_of_pasting(monkeypatch):
    pasted = []
    monkeypatch.setattr(app_mod.system, "paste_text", lambda *a: pasted.append(a))
    c, taken = _controller(take=True)
    c._done(_result())
    assert taken == ["Hello there."]
    assert pasted == []
    assert c.busy is False and c._last_text == "Hello there."
    assert c.history.rows and c.history.rows[0][3] == "Hello there."
    assert c.overlay.states[-1] == ("idle", "dictate")
