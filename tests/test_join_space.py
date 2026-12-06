"""Dictating again into the same app within 60 s gets a leading space so sentences don't stick together."""
from utter.app import join_space

LAST = ("notepad", 100.0, "This is the first sentence.")


def test_same_app_soon_adds_space():
    assert join_space("Second one.", LAST, "notepad", 130.0) == " Second one."


def test_other_app_or_too_late_or_first_time_unchanged():
    assert join_space("Second one.", LAST, "slack", 130.0) == "Second one."
    assert join_space("Second one.", LAST, "notepad", 161.0) == "Second one."
    assert join_space("Second one.", None, "notepad", 130.0) == "Second one."
    assert join_space("Second one.", LAST, "", 130.0) == "Second one."


def test_no_double_space_or_space_before_punctuation():
    assert join_space(" already spaced", LAST, "notepad", 110.0) == " already spaced"
    assert join_space("\nnew line", LAST, "notepad", 110.0) == "\nnew line"
    assert join_space(", and more", LAST, "notepad", 110.0) == ", and more"
    ended = ("notepad", 100.0, "- item one\n")
    assert join_space("next", ended, "notepad", 110.0) == "next"


def test_empty_text_and_clock_going_back():
    assert join_space("", LAST, "notepad", 110.0) == ""
    assert join_space("Hi.", LAST, "notepad", 90.0) == "Hi."
