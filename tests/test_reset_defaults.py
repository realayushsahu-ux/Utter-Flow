"""Settings > Reset to defaults: preferences go back, the key, words and history stay unless asked."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace

from PySide6.QtWidgets import QApplication

from utter.config import RESET_KEEP, Settings, reset_to_defaults, settings


def _customised() -> Settings:
    s = Settings()
    s.hotkey = "ctrl+alt"
    s.engine = "local"
    s.language = "hinglish"
    s.sounds = False
    s.max_record_minutes = 15
    s.pill_position = "top"
    s.command_presets = {"demo": "Say it like a pirate."}
    s.groq_api_key = "demo-key-not-real"
    s.dictionary = ["Kubernetes"]
    s.snippets = {"my address": "12 Demo Street"}
    s.styles = {"personal": "very_casual", "work": "formal", "email": "formal", "other": "formal"}
    s.onboarded = True
    return s


def test_reset_restores_preferences_and_keeps_user_data():
    s = _customised()
    changed = reset_to_defaults(s)
    base = Settings()
    for k in ("hotkey", "engine", "language", "sounds", "max_record_minutes", "pill_position", "command_presets"):
        assert getattr(s, k) == getattr(base, k)
        assert k in changed
    assert s.groq_api_key == "demo-key-not-real"
    assert s.dictionary == ["Kubernetes"]
    assert s.snippets == {"my address": "12 Demo Street"}
    assert s.styles["personal"] == "very_casual"
    assert s.onboarded is True
    assert not set(changed) & set(RESET_KEEP)


def test_reset_on_defaults_changes_nothing():
    assert reset_to_defaults(Settings()) == []


def test_reset_does_not_share_mutable_defaults():
    s = _customised()
    reset_to_defaults(s)
    s.command_presets["extra"] = "x"
    assert "extra" not in Settings().command_presets


class _History:
    def __init__(self):
        self.cleared = 0

    def clear(self):
        self.cleared += 1


def _page(history):
    QApplication.instance() or QApplication([])
    from utter.ui.main_window import SettingsPage
    return SettingsPage(SimpleNamespace(history=history))


def test_settings_page_reset_updates_controls_and_keeps_history():
    old = settings.s
    settings.s = _customised()
    try:
        hist = _History()
        page = _page(hist)
        assert page.engine.currentData() == "local"
        emitted = []
        page.changed.connect(emitted.append)
        changed = page.reset_settings()
        assert hist.cleared == 0
        assert set(emitted) == set(changed)
        assert page.engine.currentData() == Settings().engine
        assert page.lang.currentData() == Settings().language
        assert page.rec_limit.currentData() == Settings().max_record_minutes
        assert page.toggles["sounds"].isChecked() is True
        assert page.key.text() == "demo-key-not-real"
    finally:
        settings.s = old
        settings.save()


def test_settings_page_reset_can_clear_history():
    old = settings.s
    settings.s = _customised()
    try:
        hist = _History()
        _page(hist).reset_settings(clear_history=True)
        assert hist.cleared == 1
    finally:
        settings.s = old
        settings.save()
