"""Hindi-mode silence, Hindi voice commands, and AI fallbacks (no network)."""
import pytest

from utter import ai, formatter, transcriber
from utter.config import Settings


@pytest.mark.parametrize("text", ["धन्यवाद।", "धन्यवाद", "देखने के लिए धन्यवाद!"])
def test_made_up_hindi_thanks_on_silence_is_dropped(text):
    assert transcriber.is_hallucination(text)


def test_real_hindi_speech_is_kept():
    assert not transcriber.is_hallucination("मदद के लिए धन्यवाद, कल मिलते हैं।")


def test_hindi_voice_commands_break_the_line():
    s = Settings()
    assert formatter.format_text("pehla point nayi line doosra point", s) == "Pehla point\nDoosra point"
    assert formatter.format_text("pehla point naya paragraph doosra point", s) == "Pehla point\n\nDoosra point"


def test_talking_about_a_line_in_hindi_is_kept():
    assert formatter.format_text("ek nayi line likho", Settings()) == "Ek nayi line likho"


class _Resp:
    def __init__(self, status, text=""):
        self.status_code, self._text = status, text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return {"choices": [{"message": {"content": self._text}}]}


def _fake_groq(monkeypatch, replies):
    used = []

    class Session:
        def post(self, url, json=None, **kw):
            used.append(json["model"])
            return replies[len(used) - 1]
    monkeypatch.setattr(ai.net, "groq_session", lambda: Session())
    monkeypatch.setattr(ai, "_available", list(ai.FAST_MODELS))
    return used


def test_rate_limited_model_falls_through_to_the_next(monkeypatch):
    used = _fake_groq(monkeypatch, [_Resp(429), _Resp(200, "Clean text.")])
    s = Settings(ai_provider="groq", groq_api_key="test-key-not-real")
    assert ai._chat("hi", s, timeout=1) == "Clean text."
    assert used == ai.FAST_MODELS[:2]


def test_model_list_is_refreshed_after_every_model_failed(monkeypatch):
    _fake_groq(monkeypatch, [_Resp(404)] * len(ai.FAST_MODELS))
    s = Settings(ai_provider="groq", groq_api_key="test-key-not-real")
    with pytest.raises(RuntimeError):
        ai._chat("hi", s, timeout=1)
    assert ai._available is None


def test_cleanup_never_switches_hinglish_to_hindi_script(monkeypatch):
    said = "Kal main office thoda late aaunga"
    monkeypatch.setattr(ai, "_chat", lambda *a, **k: "कल मैं ऑफिस थोड़ा लेट आऊंगा")
    assert ai.polish(said, Settings(), "casual") == said
    monkeypatch.setattr(ai, "_chat", lambda *a, **k: "Kal main office thoda late aaunga.")
    assert ai.polish(said, Settings(), "casual") == said + "."
