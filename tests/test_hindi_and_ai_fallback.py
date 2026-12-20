"""Hindi-mode silence, Hindi voice commands, and AI fallbacks (no network)."""
import pytest

from utter import transcriber


@pytest.mark.parametrize("text", ["धन्यवाद।", "धन्यवाद", "देखने के लिए धन्यवाद!"])
def test_made_up_hindi_thanks_on_silence_is_dropped(text):
    assert transcriber.is_hallucination(text)


def test_real_hindi_speech_is_kept():
    assert not transcriber.is_hallucination("मदद के लिए धन्यवाद, कल मिलते हैं।")
