"""Tests for the quiet-voice boost (pure numpy, no microphone, no network)."""
import numpy as np

from utter.transcriber import Transcriber, boost_quiet

SR = 16000


def _tone(amp, seconds=1.0):
    t = np.arange(int(SR * seconds)) / SR
    return (amp * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def test_quiet_audio_is_raised_to_target():
    out = boost_quiet(_tone(0.08))
    assert out.dtype == np.float32
    assert abs(float(np.max(np.abs(out))) - 0.5) < 0.01


def test_normal_audio_is_unchanged():
    audio = _tone(0.6)
    assert boost_quiet(audio) is audio


def test_gain_is_capped():
    out = boost_quiet(_tone(0.02))
    assert abs(float(np.max(np.abs(out))) - 0.2) < 0.01   # 10x cap, not 25x


def test_empty_and_silent_audio_left_alone():
    empty = np.zeros(0, np.float32)
    assert boost_quiet(empty) is empty
    silent = np.zeros(SR, np.float32)
    assert boost_quiet(silent) is silent


class _S:
    engine = "local"
    groq_api_key = ""


def test_transcribe_passes_boosted_audio_to_engine():
    tr = Transcriber()
    seen = {}

    def fake_local(audio, s):
        seen["peak"] = float(np.max(np.abs(audio)))
        return "demo text"

    tr._local = fake_local
    assert tr.transcribe(_tone(0.05, 2.0), _S()) == "demo text"
    assert seen["peak"] > 0.4
