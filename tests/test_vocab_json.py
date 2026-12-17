"""Dictionary, replacements and snippets can be exported to / imported from a JSON file."""
import json
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from utter.config import Settings, export_vocab, import_vocab


def demo() -> Settings:
    s = Settings()
    s.dictionary = ["Kubernetes", "Namaste"]
    s.replacements = {"cloud code": "Claude Code"}
    s.snippets = {"demo sign off": "Thanks,\nDemo Team"}
    return s


def test_export_has_only_vocab():
    data = json.loads(export_vocab(demo()))
    assert set(data) == {"utter_vocab", "dictionary", "replacements", "snippets"}
    assert data["dictionary"] == ["Kubernetes", "Namaste"]
    assert data["snippets"]["demo sign off"].endswith("Demo Team")


def test_round_trip_into_empty_settings():
    s = Settings()
    counts = import_vocab(s, export_vocab(demo()))
    assert counts == {"dictionary": 2, "replacements": 1, "snippets": 1}
    assert s.dictionary == ["Kubernetes", "Namaste"] and s.replacements == {"cloud code": "Claude Code"}


def test_import_merges_and_skips_duplicates():
    s = demo()
    text = json.dumps({"dictionary": ["Namaste", "OpenAI", " "],
                       "replacements": {"cloud code": "Claude Code", "jay son": "JSON"}})
    counts = import_vocab(s, text)
    assert counts == {"dictionary": 1, "replacements": 1, "snippets": 0}
    assert s.dictionary == ["Kubernetes", "Namaste", "OpenAI"]
    assert s.snippets == {"demo sign off": "Thanks,\nDemo Team"}


@pytest.mark.parametrize("text", ["not json", "[1, 2]", '{"other": 1}', '{"dictionary": "oops"}'])
def test_bad_files_raise_value_error(text):
    s = demo()
    with pytest.raises(ValueError):
        import_vocab(s, text)
    assert s.dictionary == ["Kubernetes", "Namaste"]


def test_dictionary_page_has_import_export_buttons():
    from types import SimpleNamespace
    from PySide6.QtWidgets import QApplication, QPushButton
    from utter.ui.main_window import DictionaryPage

    QApplication.instance() or QApplication([])
    page = DictionaryPage(SimpleNamespace())
    texts = {b.text() for b in page.findChildren(QPushButton)}
    assert {"Import", "Export"} <= texts


def test_import_skips_dictionary_words_that_differ_only_in_case():
    s = demo()
    counts = import_vocab(s, json.dumps({"dictionary": ["kubernetes", "OpenAI", "openai", "NAMASTE"]}))
    assert counts["dictionary"] == 1
    assert s.dictionary == ["Kubernetes", "Namaste", "OpenAI"]


def test_import_skips_values_that_are_not_text():
    s = Settings()
    text = json.dumps({"dictionary": ["Namaste", None, True, ["x"], 42],
                       "replacements": {"brb": None, "demo app": "DemoApp", "flag": False},
                       "snippets": {"my pin": 1234, "empty": None, "list": ["a"]}})
    counts = import_vocab(s, text)
    assert s.dictionary == ["Namaste", "42"]
    assert s.replacements == {"demo app": "DemoApp"}
    assert s.snippets == {"my pin": "1234"}
    assert counts == {"dictionary": 2, "replacements": 1, "snippets": 1}
