"""Short, already-tidy dictation skips the AI cleanup call."""
import pytest

from utter.formatter import already_clean


@pytest.mark.parametrize("text", [
    "See you at the meeting tomorrow.",
    "Can you send me the report?",
    "Kal milte hain office mein.",
    "That sounds great!",
    "My PIN is 1 1 2 2.",                            # repeated numbers are not a stutter
    "Dial 9 9 9 now.",
    "Okay bye bye, see you tomorrow.",               # repeated on purpose, not a stutter
    "Dheere dheere chalo yaar.",
])
def test_clean_text_skips_ai(text):
    assert already_clean(text)


@pytest.mark.parametrize("text", [
    "",
    "see you at the meeting tomorrow.",              # not capitalised
    "See you at the meeting tomorrow",               # no end punctuation
    "Um, see you at the meeting tomorrow.",          # filler
    "See you at 5, no wait, at 6.",                  # self-correction
    "Actually let's meet on Friday.",                # correction cue
    "I I think we should go.",                       # stutter
    "We need 2 2 boxes, the the red ones.",          # word stutter next to numbers
    "Bye bye, I I will call you later.",             # a real stutter next to a kept repeat
    "Kal milte hain, matlab parson milte hain.",     # Hinglish correction
    "This is a much longer sentence that goes on and on with many words in it.",  # too long
])
def test_messy_text_still_uses_ai(text):
    assert not already_clean(text)
