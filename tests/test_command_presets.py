"""Command Mode presets: say a short name, the AI gets the full instruction."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace

from PySide6.QtWidgets import QApplication

from utter import ai
from utter.config import COMMAND_PRESETS, Settings

PRESETS = {"shorter": "FULL-SHORTER", "fix grammar": "FULL-GRAMMAR", "bullet points": "FULL-BULLETS"}


def test_exact_and_spoken_variants_expand():
    assert ai.expand_preset("shorter", PRESETS) == "FULL-SHORTER"
    assert ai.expand_preset("Make it shorter.", PRESETS) == "FULL-SHORTER"
    assert ai.expand_preset("Please fix grammar, please", PRESETS) == "FULL-GRAMMAR"
    assert ai.expand_preset("Turn this into bullet points!", PRESETS) == "FULL-BULLETS"


def test_unknown_instruction_passes_through():
    assert ai.expand_preset("translate to Hindi", PRESETS) == "translate to Hindi"
    assert ai.expand_preset("make it shorter and funnier", PRESETS) == "make it shorter and funnier"
    assert ai.expand_preset("", PRESETS) == ""
    assert ai.expand_preset("shorter", {}) == "shorter"


def test_defaults_are_copied_per_settings():
    a, b = Settings(), Settings()
    assert a.command_presets == COMMAND_PRESETS
    a.command_presets["x"] = "y"
    assert "x" not in b.command_presets and "x" not in COMMAND_PRESETS


def test_command_sends_full_instruction(monkeypatch):
    seen = {}
    monkeypatch.setattr(ai, "_chat", lambda prompt, s, timeout, smart=False: seen.setdefault("p", prompt) and "ok")
    s = SimpleNamespace(command_presets={"shorter": "Make this much shorter."})
    assert ai.command("Make it shorter", "Some long demo sentence here.", s) == "ok"
    assert "Instruction: Make this much shorter." in seen["p"]


def test_settings_box_builds():
    QApplication.instance() or QApplication([])
    from utter.config import settings
    from utter.ui.main_window import CommandPresetsBox
    settings.s.command_presets = {"shorter": "demo instruction"}
    box = CommandPresetsBox()
    assert box.box.count() == 1
    box._remove("shorter")
    assert box.box.count() == 1 and settings.s.command_presets == {}
    box._reset()
    assert settings.s.command_presets == COMMAND_PRESETS
