from datetime import datetime
from types import SimpleNamespace

from utter import formatter as f

NOW = datetime(2026, 3, 4, 15, 7)


def test_fill_all_vars():
    out = f.fill_snippet_vars("Sent {day}, {date} at {time}", NOW)
    assert out == "Sent Wednesday, 4 March 2026 at 3:07 PM"


def test_morning_and_midnight_times():
    assert f.fill_snippet_vars("{time}", datetime(2026, 3, 4, 0, 5)) == "12:05 AM"
    assert f.fill_snippet_vars("{TIME}", datetime(2026, 3, 4, 9, 30)) == "9:30 AM"


def test_unknown_braces_left_alone():
    assert f.fill_snippet_vars("{name} and {}", NOW) == "{name} and {}"


def test_snippets_get_vars_filled(monkeypatch):
    monkeypatch.setattr(f, "fill_snippet_vars",
                        lambda t, now=None, _real=f.fill_snippet_vars: _real(t, NOW))
    assert f.match_snippet("today", {"today": "{date}"}) == "4 March 2026"
    s = SimpleNamespace(snippets={"stamp": "[{day}]"}, replacements={}, dictionary=[],
                        voice_commands=True, remove_fillers=True)
    assert f.format_text("note stamp done", s) == "Note [Wednesday] done"
