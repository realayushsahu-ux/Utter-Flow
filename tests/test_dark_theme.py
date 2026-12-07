"""Dark theme for the main window, following Windows' app mode."""
import os
import re

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from unittest import mock

from PySide6.QtWidgets import QApplication

from utter.ui import theme


def test_light_stylesheet_is_unchanged():
    assert theme.stylesheet(False) == theme.QSS


def test_every_light_colour_has_a_dark_twin():
    used = {h.upper() for h in re.findall(r"#[0-9A-Fa-f]{6}", theme.QSS)}
    keep = {"#8B5CF6", "#FF7A59", "#F4F2FA"}           # accents, and the banner text that stays light
    assert used - keep <= set(theme.DARK)


def test_dark_stylesheet_swaps_colours():
    dark = theme.stylesheet(True)
    assert "#FBFAF7" not in dark and "#141318" in dark      # window background
    assert "#1C1A22" not in dark                            # body text
    assert dark.rstrip().endswith(theme.DARK_EXTRA.strip())


def test_windows_setting_is_read_safely():
    with mock.patch("winreg.OpenKey", side_effect=OSError):
        assert theme.windows_dark() is False


def test_apply_and_colour_helper():
    app = QApplication.instance() or QApplication([])
    try:
        assert theme.apply(app, dark=True) is True
        assert theme.is_dark() and theme.c("#15131C") == "#F4F2FA"
        assert app.styleSheet() == theme.stylesheet(True)
        with mock.patch.object(theme, "windows_dark", return_value=False):
            assert theme.apply(app) is False
        assert theme.c("#15131C") == "#15131C"
    finally:
        theme.apply(app, dark=False)


def test_main_window_builds_in_dark():
    from utter.ui.main_window import MainWindow, Toggle, WordsChart
    app = QApplication.instance() or QApplication([])
    theme.apply(app, dark=True)
    try:
        t = Toggle(True)
        assert not t.grab().toImage().isNull()
        ch = WordsChart()
        import datetime as dt
        ch.set_data([(dt.date.today(), 120)])
        ch.resize(300, 140)
        assert not ch.grab().toImage().isNull()
        from utter.store import History
        demo = mock.MagicMock()
        demo.history = History()
        demo.hotkeys = None
        demo.history.add("Notepad", "dictate", "", "Demo text for the dark theme test", 2.0)
        w = MainWindow(demo)
        for i in range(5):
            w.go(i)
            app.processEvents()
            assert not w.grab().toImage().isNull()
        w.close()
    finally:
        theme.apply(app, dark=False)
