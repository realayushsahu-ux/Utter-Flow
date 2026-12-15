"""Dictionary suggestions: names Whisper spells more than one way, offered as one-click words."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace

import pytest

from utter.config import settings
from utter.store import History, suggest_dictionary_words

TEXTS = [
    "I met Priyanka at the cafe. Later Priyanca sent the notes.",
    "Please ask Pryanka about the slides. Tell Priyanka thanks.",
    "The meeting moved to Monday and Monday works for everyone.",
]


@pytest.fixture(autouse=True)
def clean_lists():
    settings.s.dictionary = []
    settings.s.replacements = {}
    yield
    settings.s.dictionary = []
    settings.s.replacements = {}


def test_inconsistent_name_is_suggested_with_most_used_spelling():
    assert suggest_dictionary_words(TEXTS) == ["Priyanka"]


def test_consistent_words_and_sentence_starts_are_ignored():
    texts = ["Zorvex is great. Zorvax is great. Zorvux is great.", "We use Monday and Monday and Monday."]
    assert suggest_dictionary_words(texts) == []


def test_needs_enough_mentions():
    assert suggest_dictionary_words(["Call Priyanka now. Call Priyanca later."]) == []
    assert suggest_dictionary_words(["Call Priyanka now. Call Priyanca later."], min_count=2) == ["Priyanka"]


def test_known_words_are_not_suggested_again():
    assert suggest_dictionary_words(TEXTS, known=["priyanka"]) == []


def test_raw_texts_prefers_what_whisper_heard():
    h = History()
    h.clear()
    h.add("Notepad", "dictate", "Message Priyanca", "Message Priyanka.", 1.0)
    h.add("Notepad", "dictate", "", "Only cleaned text", 1.0)
    assert h.raw_texts() == ["Only cleaned text", "Message Priyanca"]
    h.clear()


def test_page_shows_and_accepts_suggestion(monkeypatch):
    from PySide6.QtWidgets import QApplication, QPushButton
    from utter.ui.main_window import DictionaryPage
    QApplication.instance() or QApplication([])
    monkeypatch.setattr(settings, "save", lambda: None)
    fake_history = SimpleNamespace(raw_texts=lambda: TEXTS)
    page = DictionaryPage(SimpleNamespace(history=fake_history))
    assert page.suggested_words() == ["Priyanka"]
    buttons = [b for b in page.suggestions.findChildren(QPushButton) if "Priyanka" in b.text()]
    assert buttons
    buttons[0].click()
    assert settings.s.dictionary == ["Priyanka"]
    assert page.suggested_words() == []


def test_page_builds_without_history():
    from PySide6.QtWidgets import QApplication
    from utter.ui.main_window import DictionaryPage
    QApplication.instance() or QApplication([])
    page = DictionaryPage(SimpleNamespace())
    assert page.suggested_words() == []


def test_possessive_counts_as_the_name_itself():
    texts = ["I read Priyanka's notes. Then Priyanca's slides.", "Ask Priyanka's team. Ask Pryanka too."]
    assert suggest_dictionary_words(texts) == ["Priyanka"]
