"""The pill rebuilds itself after sleep or when Windows stops drawing it."""
import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication  # noqa: E402

from utter.ui.overlay import Overlay  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def pill(app):
    o = Overlay()
    o._guard.stop()                    # drive the watchdog by hand
    yield o
    o.close()


def test_healthy_pill_is_left_alone(pill):
    pill._last_paint = time.time()
    pill._watchdog()
    assert pill.rebuilds == 0


def test_rebuilds_after_pc_sleep(pill):
    pill._last_paint = time.time()
    pill._last_guard = time.time() - 600        # 10 min gap between ticks
    pill._watchdog()
    assert pill.rebuilds == 1
    assert pill.isVisible()


def test_rebuilds_when_drawing_stops(pill):
    pill._last_paint = time.time() - 30
    pill._watchdog()
    assert pill.rebuilds == 1
    assert pill.isVisible()


def test_backs_off_while_screen_stays_dark(pill):
    for _ in range(12):
        pill._last_paint = time.time() - 30    # e.g. screen locked: paints never come back
        pill._last_guard = time.time()
        pill._watchdog()
    assert 3 <= pill.rebuilds <= 5             # not a rebuild every 1.5 s


def test_hidden_idle_pill_is_not_rebuilt(pill):
    pill.show_idle = False
    pill._last_paint = time.time() - 30
    pill._watchdog()
    assert pill.rebuilds == 0
