"""A local model name the Settings list doesn't know (old or hand-edited settings.json) must not crash the page."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace

from PySide6.QtWidgets import QApplication

from utter.config import settings


def test_unknown_local_model_shows_default_without_saving(monkeypatch):
    QApplication.instance() or QApplication([])
    from utter.ui.main_window import SettingsPage
    monkeypatch.setattr(settings.s, "local_model", "large-v3")
    saved = []
    monkeypatch.setattr(settings, "save", lambda: saved.append(1))
    page = SettingsPage(SimpleNamespace(history=None))
    assert page.model.currentData() == "base"
    assert settings.s.local_model == "large-v3" and not saved


def test_known_local_model_is_selected(monkeypatch):
    QApplication.instance() or QApplication([])
    from utter.ui.main_window import SettingsPage
    monkeypatch.setattr(settings.s, "local_model", "small")
    page = SettingsPage(SimpleNamespace(history=None))
    assert page.model.currentData() == "small"
