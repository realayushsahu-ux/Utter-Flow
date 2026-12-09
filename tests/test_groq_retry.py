"""Groq retry/fallback behaviour, with the network fully mocked (no real API calls)."""
import numpy as np
import pytest
import requests

from utter import transcriber as tr
from utter.config import Settings

SR = 16000


class FakeResp:
    def __init__(self, status, text="hello there"):
        self.status_code = status
        self.text = "server says no"
        self._json = {"text": text}

    def json(self):
        return self._json


@pytest.fixture
def setup(monkeypatch):
    monkeypatch.setattr(tr, "RETRY_DELAY", 0)
    s = Settings(engine="groq", groq_api_key="test-key-not-real", language="en")
    t = tr.Transcriber()
    calls = {"post": 0, "local": 0}

    def fake_local(audio, settings):
        calls["local"] += 1
        return "offline text"
    monkeypatch.setattr(t, "_local", fake_local)
    audio = (0.3 * np.sin(np.arange(SR) / 10)).astype(np.float32)
    return s, t, calls, audio, monkeypatch


def _script(monkeypatch, calls, outcomes):
    def fake_post(*a, **k):
        calls["post"] += 1
        o = outcomes[min(calls["post"], len(outcomes)) - 1]
        if isinstance(o, Exception):
            raise o
        return o
    monkeypatch.setattr(tr.net, "groq_session", lambda: type("FakeSession", (), {"post": staticmethod(fake_post)})())


def test_success_first_try(setup):
    s, t, calls, audio, mp = setup
    _script(mp, calls, [FakeResp(200, "hi")])
    assert t.transcribe(audio, s) == "hi"
    assert calls == {"post": 1, "local": 0}


def test_timeout_then_success_retries_once(setup):
    s, t, calls, audio, mp = setup
    _script(mp, calls, [requests.Timeout(), FakeResp(200, "second try")])
    assert t.transcribe(audio, s) == "second try"
    assert calls == {"post": 2, "local": 0}


def test_server_error_twice_falls_back_to_local(setup):
    s, t, calls, audio, mp = setup
    _script(mp, calls, [FakeResp(503), FakeResp(502)])
    assert t.transcribe(audio, s) == "offline text"
    assert calls == {"post": 2, "local": 1}


def test_no_internet_falls_back_to_local(setup):
    s, t, calls, audio, mp = setup
    _script(mp, calls, [requests.ConnectionError()])
    assert t.transcribe(audio, s) == "offline text"
    assert calls == {"post": 2, "local": 1}


def test_wrong_key_is_not_retried(setup):
    s, t, calls, audio, mp = setup
    _script(mp, calls, [FakeResp(401)])
    with pytest.raises(tr.GroqHTTPError) as e:
        t.transcribe(audio, s)
    assert e.value.status == 401
    assert calls == {"post": 1, "local": 0}


def test_rate_limit_falls_back_to_local_with_notice(setup):
    s, t, calls, audio, mp = setup
    _script(mp, calls, [FakeResp(429)])
    assert t.transcribe(audio, s) == "offline text"
    assert calls == {"post": 1, "local": 1}
    assert t.last_notice == "Groq busy - using offline model"


def test_notice_cleared_on_next_success(setup):
    s, t, calls, audio, mp = setup
    _script(mp, calls, [FakeResp(429), FakeResp(200, "back online")])
    t.transcribe(audio, s)
    assert t.transcribe(audio, s) == "back online"
    assert t.last_notice == ""
