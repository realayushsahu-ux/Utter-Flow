"""Setting for the pill position: bottom centre (default) or top centre."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace

from PySide6.QtWidgets import QApplication

from utter.config import Settings, settings
from utter.ui.overlay import H, Overlay


def test_default_is_bottom():
    assert Settings().pill_position == "bottom"


def test_overlay_moves_between_bottom_and_top():
    app = QApplication.instance() or QApplication([])
    o = Overlay()
    try:
        o.set_state("recording")
        o.cur_w, o.cur_h = o._target()
        g = (QApplication.screenAt(o.pos()) or QApplication.primaryScreen()).availableGeometry()

        o.set_position("bottom")
        assert o.y() == g.bottom() - H - 4
        assert o._pill().bottom() == H - 10          # pill hugs the lower edge of the window

        o.set_position("top")
        assert o.y() == g.top() + 4
        assert o._pill().top() == 10                 # pill hugs the upper edge of the window
        assert not o.grab().toImage().isNull()

        o.set_position("sideways")                   # unknown value falls back to bottom
        assert o.position == "bottom"
    finally:
        o._timer.stop()
        o._guard.stop()
        o.close()
        app.processEvents()


def test_settings_combo_saves_choice():
    QApplication.instance() or QApplication([])
    from utter.ui.main_window import SettingsPage
    old = settings.s.pill_position
    try:
        page = SettingsPage(SimpleNamespace())
        seen = []
        page.changed.connect(seen.append)
        page.pill_pos.setCurrentIndex(1)
        assert settings.s.pill_position == "top"
        assert "pill_position" in seen
        page.close()
    finally:
        settings.s.pill_position = old
        settings.save()
