"""Unhandled errors are written to the log instead of disappearing."""
import sys
import threading

from utter import app as A


def test_unhandled_errors_are_logged(monkeypatch, tmp_path):
    lines = []
    monkeypatch.setattr(A, "log", lines.append)
    monkeypatch.setattr(A, "CRASH_LOG", tmp_path / "crash.log")
    old_hook, old_thread_hook = sys.excepthook, threading.excepthook
    try:
        A.install_crash_logging()
        try:
            raise ValueError("demo failure")
        except ValueError:
            sys.excepthook(*sys.exc_info())
        t = threading.Thread(target=lambda: 1 / 0)
        t.start()
        t.join()
    finally:
        sys.excepthook, threading.excepthook = old_hook, old_thread_hook
        import faulthandler
        faulthandler.disable()
    assert any("demo failure" in l for l in lines)
    assert any("ZeroDivisionError" in l for l in lines)
    assert "Utter started" in (tmp_path / "crash.log").read_text()
