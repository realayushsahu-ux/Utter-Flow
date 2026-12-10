"""Groq-only use: the offline model is freed after 15 idle minutes and reloads when needed."""
import time
from types import SimpleNamespace

from utter import app as app_mod
from utter import transcriber as tr
from utter.config import settings


def loaded_transcriber(used_at: float) -> tr.Transcriber:
    t = tr.Transcriber()
    t._model = object()
    t._model_name = "base"
    t._last_used = used_at
    return t


def test_model_is_kept_while_recently_used():
    t = loaded_transcriber(used_at=1000.0)
    assert t.unload_if_idle(now=1000.0 + tr.IDLE_UNLOAD_SECONDS - 1) is False
    assert t._model is not None


def test_model_is_freed_after_idle_period():
    t = loaded_transcriber(used_at=1000.0)
    assert t.unload_if_idle(now=1000.0 + tr.IDLE_UNLOAD_SECONDS) is True
    assert t._model is None and t._model_name is None


def test_nothing_to_free_when_no_model_loaded():
    assert tr.Transcriber().unload_if_idle(now=10**9) is False


def test_model_busy_is_never_freed():
    t = loaded_transcriber(used_at=0.0)
    with t._lock:                      # loading / transcribing right now
        assert t.unload_if_idle(now=10**9) is False
    assert t._model is not None


def test_loading_marks_the_model_as_used():
    t = loaded_transcriber(used_at=0.0)
    t.load_local("base")              # already loaded: returns at once, but counts as use
    assert time.monotonic() - t._last_used < 5
    assert t.unload_if_idle() is False


def fake_app(unloaded, busy=False):
    return SimpleNamespace(busy=busy, transcriber=SimpleNamespace(
        unload_if_idle=lambda: unloaded.append(1) or True))


def test_app_frees_model_only_in_groq_mode(monkeypatch):
    monkeypatch.setattr(app_mod, "log", lambda m: None)
    monkeypatch.setattr(settings.s, "groq_api_key", "demo-key")
    calls = []

    monkeypatch.setattr(settings.s, "engine", "local")
    assert app_mod.UtterApp._free_idle_model(fake_app(calls)) is False
    assert calls == []

    monkeypatch.setattr(settings.s, "engine", "groq")
    assert app_mod.UtterApp._free_idle_model(fake_app(calls, busy=True)) is False
    assert calls == []
    assert app_mod.UtterApp._free_idle_model(fake_app(calls)) is True
    assert calls == [1]


def test_app_keeps_model_without_groq_key(monkeypatch):
    monkeypatch.setattr(settings.s, "engine", "groq")
    monkeypatch.setattr(settings.s, "groq_api_key", "")
    calls = []
    assert app_mod.UtterApp._free_idle_model(fake_app(calls)) is False
    assert calls == []
