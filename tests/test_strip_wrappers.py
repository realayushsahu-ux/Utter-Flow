"""The AI's wrapping quotes are removed, but quotes that belong to the text are kept."""
from types import SimpleNamespace

import pytest

from utter import ai


@pytest.mark.parametrize("out, original, expected", [
    ('"See you at five tomorrow."', "see you at five tomorrow", "See you at five tomorrow."),
    ("<<<Hello there, how are you?>>>", "hello there how are you", "Hello there, how are you?"),
    ("'Done for today.'", "done for today", "Done for today."),
    ("'It's done for today.'", "its done for today", "It's done for today."),
    # the same quote inside: these quotes are part of the text
    ('"Ship it," she said, "today."', "ship it she said today", '"Ship it," she said, "today."'),
    # the input itself was quoted
    ('"Lunch at one."', '"lunch at one"', '"Lunch at one."'),
])
def test_strip_wrappers(out, original, expected):
    assert ai._strip_wrappers(out, original) == expected


def test_polish_keeps_quotes_that_belong_to_the_text(monkeypatch):
    monkeypatch.setattr(ai, "_chat", lambda prompt, s, timeout, smart=False: '"Ship it," she said, "today."')
    s = SimpleNamespace(ai_provider="ollama")
    assert ai.polish("ship it she said today", s, "formal") == '"Ship it," she said, "today."'
