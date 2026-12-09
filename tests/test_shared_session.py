"""All Groq calls share one requests.Session (warm connection); no real network is used."""
import numpy as np
import requests

from utter import ai, net, transcriber as tr
from utter.config import Settings


def test_same_session_is_reused():
    net.reset()
    a = net.groq_session()
    assert isinstance(a, requests.Session)
    assert net.groq_session() is a
    net.reset()
    assert net.groq_session() is not a
    net.reset()


class _Resp:
    status_code = 200
    ok = True
    text = ""

    def __init__(self, data):
        self._data = data

    def json(self):
        return self._data

    def raise_for_status(self):
        pass


def test_ai_and_transcriber_go_through_the_shared_session(monkeypatch):
    seen = []

    class FakeSession:
        def get(self, url, **k):
            seen.append(("get", url))
            return _Resp({"data": [{"id": "openai/gpt-oss-20b"}]})

        def post(self, url, **k):
            seen.append(("post", url))
            if "chat" in url:
                return _Resp({"choices": [{"message": {"content": "Demo text."}}]})
            return _Resp({"text": "demo words"})

    def no_direct(*a, **k):
        raise AssertionError("Groq call bypassed the shared session")

    monkeypatch.setattr(net, "groq_session", lambda: FakeSession())
    monkeypatch.setattr(requests, "post", no_direct)
    monkeypatch.setattr(requests, "get", no_direct)
    monkeypatch.setattr(ai, "_available", None)

    s = Settings(engine="groq", ai_provider="groq", groq_api_key="test-key-not-real", language="en")
    assert ai._chat("demo prompt", s, timeout=5) == "Demo text."
    audio = (0.3 * np.sin(np.arange(16000) / 10)).astype(np.float32)
    assert tr.Transcriber()._groq(audio, s) == "demo words"
    assert [m for m, _ in seen] == ["get", "post", "post"]
