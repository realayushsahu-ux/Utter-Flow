"""Setting for the maximum recording length (default 6 minutes)."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace

from PySide6.QtWidgets import QApplication

from utter.config import RECORD_LIMIT_CHOICES, Settings, record_limit_seconds, settings


def test_default_is_six_minutes():
    assert Settings().max_record_minutes == 6
    assert record_limit_seconds(Settings().max_record_minutes) == 360
    assert 6 in RECORD_LIMIT_CHOICES


def test_limit_is_clamped_and_bad_values_fall_back():
    assert record_limit_seconds(10) == 600
    assert record_limit_seconds(0) == 60          # never shorter than a minute
    assert record_limit_seconds(-5) == 60
    assert record_limit_seconds(500) == 1800      # never longer than 30 minutes
    assert record_limit_seconds("abc") == 360
    assert record_limit_seconds(None) == 360
    assert record_limit_seconds(float("nan")) == 360


def test_settings_combo_saves_choice():
    QApplication.instance() or QApplication([])
    from utter.ui.main_window import SettingsPage
    old = settings.s.max_record_minutes
    try:
        settings.s.max_record_minutes = 6
        page = SettingsPage(SimpleNamespace())
        assert page.rec_limit.currentData() == 6
        seen = []
        page.changed.connect(seen.append)
        page.rec_limit.setCurrentIndex(page.rec_limit.findData(15))
        assert settings.s.max_record_minutes == 15
        assert "max_record_minutes" in seen
        page.close()
    finally:
        settings.s.max_record_minutes = old
        settings.save()


def test_hand_edited_value_stays_selectable():
    QApplication.instance() or QApplication([])
    from utter.ui.main_window import SettingsPage
    old = settings.s.max_record_minutes
    try:
        settings.s.max_record_minutes = 8
        page = SettingsPage(SimpleNamespace())
        assert page.rec_limit.currentData() == 8
        page.close()
    finally:
        settings.s.max_record_minutes = old
        settings.save()
