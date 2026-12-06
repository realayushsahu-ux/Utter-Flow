"""History "Add word": save a picked word to the dictionary or as a replacement."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from utter.config import settings
from utter.ui.main_window import add_to_dictionary


@pytest.fixture(autouse=True)
def clean_lists():
    settings.s.dictionary = []
    settings.s.replacements = {}
    yield
    settings.s.dictionary = []
    settings.s.replacements = {}


def test_word_only_goes_to_dictionary():
    assert add_to_dictionary("  Kubernetes, ") == "word"
    assert settings.s.dictionary == ["Kubernetes"]
    assert settings.s.replacements == {}


def test_word_is_not_added_twice():
    add_to_dictionary("Zephyrly")
    add_to_dictionary("Zephyrly")
    assert settings.s.dictionary == ["Zephyrly"]


def test_with_write_becomes_replacement():
    assert add_to_dictionary("cloud code", "Claude Code") == "replacement"
    assert settings.s.replacements == {"cloud code": "Claude Code"}
    assert settings.s.dictionary == []


def test_same_spelling_is_just_a_word():
    assert add_to_dictionary("OpenAI", "OpenAI") == "word"
    assert settings.s.dictionary == ["OpenAI"]


def test_empty_saves_nothing():
    assert add_to_dictionary("   ", "Something") == ""
    assert settings.s.dictionary == [] and settings.s.replacements == {}


def test_dialog_builds_with_selection():
    from PySide6.QtWidgets import QApplication
    from utter.ui.main_window import AddWordDialog
    QApplication.instance() or QApplication([])
    d = AddWordDialog(None, " Priyanka ")
    assert d.heard.text() == "Priyanka"
    assert d.write.text() == ""
