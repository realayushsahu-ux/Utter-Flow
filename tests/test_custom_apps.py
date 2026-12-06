"""Style page: the user's own app names (process names) per category."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from utter.config import app_key, settings
from utter.system import categorize
from utter.ui.main_window import add_custom_app, remove_custom_app


@pytest.fixture(autouse=True)
def clean_apps():
    settings.s.custom_apps = {}
    yield
    settings.s.custom_apps = {}


def test_app_key_normalises():
    assert app_key("  Figma.EXE ") == "figma"
    assert app_key('"signal.exe"') == "signal"
    assert app_key("   ") == ""


def test_add_and_remove():
    assert add_custom_app("work", "Figma.exe") == "figma"
    add_custom_app("work", "figma")
    assert settings.s.custom_apps == {"work": ["figma"]}
    remove_custom_app("work", "figma")
    assert settings.s.custom_apps == {"work": []}


def test_app_moves_between_categories():
    add_custom_app("work", "demoapp")
    add_custom_app("personal", "DemoApp")
    assert settings.s.custom_apps == {"work": [], "personal": ["demoapp"]}


def test_bad_input_saves_nothing():
    assert add_custom_app("work", "  ") == ""
    assert add_custom_app("nope", "figma") == ""
    assert settings.s.custom_apps == {}


def test_custom_app_wins_over_builtin_lists():
    assert categorize("figma", "Demo board") == "other"
    assert categorize("figma", "Demo board", {"work": ["figma"]}) == "work"
    assert categorize("slack", "Demo channel", {"personal": ["slack"]}) == "personal"
    assert categorize("slack", "Demo channel", {"personal": ["figma"]}) == "work"
    assert categorize("", "Inbox", {"work": [""]}) == "email"


def test_style_page_builds_and_adds():
    from PySide6.QtWidgets import QApplication, QLineEdit
    from utter.ui.main_window import StylePage
    QApplication.instance() or QApplication([])
    add_custom_app("email", "demomail")
    page = StylePage(None)
    assert page.chips["email"].count() > 0
    edit = page.findChildren(QLineEdit)[0]
    edit.setText("notesapp.exe")
    page._add("personal", edit)
    assert settings.s.custom_apps["personal"] == ["notesapp"]
    assert edit.text() == ""
