"""Hindi-mode silence, Hindi voice commands, and AI fallbacks (no network)."""
import pytest

from utter import formatter, transcriber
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
