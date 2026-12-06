"""Long clips: drop a closing "Thank you." / "Thanks for watching." that Whisper invents in trailing silence."""
from utter.transcriber import strip_trailing_hallucination as strip

LONG, SHORT = 25.0, 5.0


def test_drops_trailing_junk_on_long_clip():
    assert strip("The report is ready for review. Thank you.", LONG) == "The report is ready for review."
    assert strip("Meeting moved to Friday. Thanks for watching!", LONG) == "Meeting moved to Friday."
    assert strip("Kal milte hain! thank you so much for watching", LONG) == "Kal milte hain!"
    assert strip("Send the file. Please subscribe.", LONG) == "Send the file."


def test_short_clip_unchanged():
    assert strip("The report is ready. Thank you.", SHORT) == "The report is ready. Thank you."


def test_keeps_real_speech():
    assert strip("Thank you.", LONG) == "Thank you."
    assert strip("I want to say thank you.", LONG) == "I want to say thank you."
    assert strip("Thank you for the notes, see you soon.", LONG) == "Thank you for the notes, see you soon."
    assert strip("", LONG) == ""
