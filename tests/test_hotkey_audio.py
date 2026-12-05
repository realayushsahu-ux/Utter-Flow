"""Tests for hotkey parsing and silence trimming (no keyboard hook, no microphone)."""
import numpy as np
import pytest

from utter.hotkey import norm, parse_combo
from utter.transcriber import trim_silence

SR = 16000


@pytest.mark.parametrize("raw, expected", [
    ("left windows", "windows"), ("right windows", "windows"), ("win", "windows"),
    ("left ctrl", "ctrl"), ("Control", "ctrl"), ("alt gr", "alt"), ("right shift", "shift"),
    ("space", "space"), ("  F9 ", "f9"), ("", ""),
])
def test_norm_aliases(raw, expected):
    assert norm(raw) == expected


def test_parse_combo_normalises_and_ignores_order():
    assert parse_combo("ctrl+windows") == frozenset({"ctrl", "windows"})
    assert parse_combo("Left Windows + Left Ctrl") == parse_combo("ctrl+windows")
    assert parse_combo("ctrl+windows+alt") > parse_combo("ctrl+windows")


def test_parse_combo_skips_empty_parts():
    assert parse_combo("ctrl++alt+") == frozenset({"ctrl", "alt"})


def _tone(seconds, amp=0.3):
    t = np.arange(int(SR * seconds)) / SR
    return (amp * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def test_trim_silence_cuts_leading_and_trailing_silence():
    rng = np.random.default_rng(0)
    quiet = lambda s: (rng.normal(0, 0.001, int(SR * s))).astype(np.float32)  # noqa: E731
    audio = np.concatenate([quiet(2.0), _tone(1.0), quiet(2.0)])
    out = trim_silence(audio)
    # speech (1 s) + about 0.2 s padding on each side, far shorter than the 5 s input
    assert 1.0 * SR <= len(out) <= 1.6 * SR


def test_trim_silence_keeps_all_speech():
    audio = _tone(1.5)
    assert len(trim_silence(audio)) == len(audio)


def test_trim_silence_leaves_pure_silence_and_tiny_clips_alone():
    silence = np.zeros(SR, np.float32)
    assert len(trim_silence(silence)) == len(silence)
    tiny = np.zeros(100, np.float32)
    assert len(trim_silence(tiny)) == 100
