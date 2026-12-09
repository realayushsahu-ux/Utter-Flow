"""Pre-roll / instant start: the Recorder keeps the last 0.3 s while warm (no real microphone)."""
import numpy as np
import pytest

from utter import audio

SR = audio.SAMPLE_RATE


class FakeStream:
    opened = 0

    def __init__(self, callback=None, **kw):
        self.callback = callback
        self.active = False
        FakeStream.opened += 1

    def start(self):
        self.active = True

    def stop(self):
        self.active = False

    def close(self):
        pass

    def push(self, value, n=512):
        self.callback(np.full((n, 1), value, np.float32), n, None, None)


@pytest.fixture
def rec(monkeypatch):
    FakeStream.opened = 0
    monkeypatch.setattr(audio.sd, "InputStream", FakeStream)
    monkeypatch.setattr(audio.Recorder, "_candidates", lambda self, name: [None])
    return audio.Recorder()


def test_warm_mic_is_not_recording_and_keeps_only_last_300ms(rec):
    rec.warm("")
    assert rec.warm_open and not rec.active
    for _ in range(40):                    # ~1.3 s of "old" sound
        rec._stream.push(0.1)
    for _ in range(10):                    # ~0.32 s just before the hotkey
        rec._stream.push(0.5)
    rec.start("", preroll=True)
    assert rec.active and FakeStream.opened == 1      # reused the open stream
    rec._stream.push(0.9)
    pcm = rec.stop(keep_warm=True)
    pre = pcm[:-512]
    assert SR * audio.PREROLL_SECONDS <= len(pre) < SR * audio.PREROLL_SECONDS + 1024
    assert np.all(pre >= 0.1) and pre[-1] == pytest.approx(0.5)
    assert pcm[-1] == pytest.approx(0.9)
    assert rec.warm_open and not rec.active


def test_ring_is_cleared_after_a_recording(rec):
    rec.warm("")
    rec._stream.push(0.4)
    rec.start("", preroll=True)
    rec.stop(keep_warm=True)
    rec.start("", preroll=True)            # nothing heard in between -> no stale pre-roll
    assert len(rec.stop(keep_warm=True)) == 0


def test_without_preroll_nothing_before_start_is_kept(rec):
    rec.warm("")
    rec._stream.push(0.4)
    rec.start("")                          # instant start off: fresh stream, no pre-roll
    assert FakeStream.opened == 2
    rec._stream.push(0.2)
    pcm = rec.stop()
    assert len(pcm) == 512 and not rec.warm_open


def test_dead_warm_stream_is_reopened(rec):
    rec.warm("")
    rec._stream.active = False             # e.g. after sleep or unplugging the mic
    rec.start("", preroll=True)
    assert FakeStream.opened == 2 and rec.active


def test_changing_mic_reopens_the_stream(rec):
    rec.warm("")
    rec.warm("Other mic")
    assert FakeStream.opened == 2


def test_level_meter_only_fires_while_recording(rec):
    levels = []
    rec.on_level = levels.append
    rec.warm("")
    rec._stream.push(0.3)
    assert levels == []
    rec.start("", preroll=True)
    rec._stream.push(0.3)
    assert len(levels) == 1
    rec.stop(discard=True)


def test_instant_start_is_off_by_default_and_shown_in_settings():
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from types import SimpleNamespace

    from PySide6.QtWidgets import QApplication, QLabel

    from utter.config import Settings
    assert Settings().instant_start is False        # mic is not kept open unless asked
    QApplication.instance() or QApplication([])
    from utter.ui.main_window import SettingsPage
    page = SettingsPage(SimpleNamespace())
    assert "Instant start" in [w.text() for w in page.findChildren(QLabel)]
    page.close()
