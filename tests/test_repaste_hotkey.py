"""Alt+Shift+Z pastes the last dictation again (fake key events, no real keyboard hook)."""
import os
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import keyboard
import pytest

import utter.hotkey as hotkey
from utter.config import Settings
from utter.hotkey import HotkeyManager


@pytest.fixture
def hk(monkeypatch):
    monkeypatch.setattr(hotkey, "mask_start_menu", lambda: None)
    calls = []
    m = HotkeyManager(on_start=lambda mode: calls.append(("start", mode)), on_stop=lambda: calls.append("stop"),
                      on_cancel=lambda: calls.append("cancel"), on_lock=lambda: None, on_mode=lambda m: None,
                      on_repaste=lambda: calls.append("repaste"))
    m.calls = calls
    return m


def press(m, name):
    return m._handle(SimpleNamespace(name=name, event_type=keyboard.KEY_DOWN))


def release(m, name):
    return m._handle(SimpleNamespace(name=name, event_type=keyboard.KEY_UP))


def test_default_setting():
    assert Settings().repaste_hotkey == "alt+shift+z"


def test_combo_fires_once_and_hides_the_key(hk):
    assert press(hk, "left alt") is True
    assert press(hk, "left shift") is True
    assert press(hk, "z") is False          # "z" is not typed
    assert press(hk, "z") is False          # auto-repeat doesn't paste again
    assert release(hk, "z") is False
    release(hk, "left shift")
    release(hk, "left alt")
    assert hk.calls == ["repaste"]


def test_plain_z_and_other_combos_pass_through(hk):
    assert press(hk, "z") is True
    release(hk, "z")
    for k in ("ctrl", "alt", "shift", "z"):
        press(hk, k)
    assert hk.calls == []                   # Ctrl+Alt+Shift+Z is someone else's shortcut


def test_custom_combo_and_disabled(hk):
    hk.configure("ctrl+windows", "space", "ctrl+windows+alt", "ctrl+shift+f9")
    press(hk, "ctrl"); press(hk, "shift"); press(hk, "f9")  # noqa: E702
    assert hk.calls == ["repaste"]
    for k in ("f9", "shift", "ctrl"):
        release(hk, k)
    hk.enabled = False
    press(hk, "ctrl"); press(hk, "shift")  # noqa: E702
    assert press(hk, "f9") is True
    assert hk.calls == ["repaste"]


def test_not_while_recording(hk):
    press(hk, "ctrl"); press(hk, "windows")  # noqa: E702
    assert hk.state == "hold"
    press(hk, "alt"); press(hk, "shift"); press(hk, "z")  # noqa: E702
    assert "repaste" not in hk.calls


def test_settings_page_has_the_button():
    from PySide6.QtWidgets import QApplication
    from utter.ui.main_window import SettingsPage
    QApplication.instance() or QApplication([])
    page = SettingsPage(SimpleNamespace(hotkeys=None, recorder=None, on_level=None))
    assert page.rp_btn.text() == "Alt + Shift + Z"
