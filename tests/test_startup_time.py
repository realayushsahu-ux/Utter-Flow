"""Startup time is measured from the first import of the package and written to the log."""
import utter
from utter import app as app_mod


def test_startup_message_formats_seconds():
    assert app_mod.startup_message(10.0, 11.234) == "startup took 1.23s"


def test_startup_message_never_negative():
    assert app_mod.startup_message(5.0, 4.0) == "startup took 0.00s"


def test_start_time_is_taken_at_package_import():
    assert isinstance(utter.STARTED, float)
    assert app_mod.STARTED == utter.STARTED


def test_startup_line_lands_in_the_log(tmp_path, monkeypatch):
    log_file = tmp_path / "utter.log"
    monkeypatch.setattr(app_mod, "LOG", log_file)
    app_mod.log(app_mod.startup_message(0.0, 0.5))
    assert log_file.read_text(encoding="utf-8").strip().endswith("startup took 0.50s")
