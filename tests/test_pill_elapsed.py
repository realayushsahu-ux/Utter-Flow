"""Hands-free pill shows how long it has been recording."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import time

from PySide6.QtWidgets import QApplication

from utter.ui.overlay import Overlay, elapsed_label


def test_elapsed_label_formats_minutes_and_seconds():
    assert elapsed_label(0) == "0:00"
    assert elapsed_label(7.9) == "0:07"
    assert elapsed_label(83) == "1:23"
    assert elapsed_label(725) == "12:05"
    assert elapsed_label(-3) == "0:00"


def test_locked_pill_is_wider_and_paints_counter():
    app = QApplication.instance() or QApplication([])
    o = Overlay()
    try:
        o.set_state("recording")
        rec_w, _ = o._target()
        o.set_state("locked")
        locked_w, _ = o._target()
        assert locked_w > rec_w
        o.t_start = time.time() - 65
        o.cur_w, o.cur_h = o._target()
        img = o.grab().toImage()          # runs paintEvent incl. the counter
        assert not img.isNull()
        bars = o._bar_rect(o._pill())
        assert bars.width() > 60          # waveform still has room next to the counter
    finally:
        o._timer.stop()
        o._guard.stop()
        o.close()
        app.processEvents()
