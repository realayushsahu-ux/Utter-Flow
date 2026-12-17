"""Opening Utter while it already runs brings the running window to the front."""
import os
import threading
import time
import uuid

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtNetwork import QLocalServer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from utter import guardian as g  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_show_request_reaches_the_running_app(app):
    name = "UtterShowTest-" + uuid.uuid4().hex[:8]
    server = QLocalServer()
    assert server.listen(name)
    got = []
    server.newConnection.connect(lambda: got.append(server.nextPendingConnection()))
    result = {}
    t = threading.Thread(target=lambda: result.setdefault("ok", g.ask_running_app_to_show(r"\\.\pipe" + "\\" + name)))
    t.start()
    end = time.time() + 5
    while (not got or t.is_alive()) and time.time() < end:
        app.processEvents()
        time.sleep(0.01)
    t.join(1)
    server.close()
    assert result.get("ok") is True
    assert got


def test_no_running_app_is_harmless():
    assert g.ask_running_app_to_show(r"\\.\pipe\UtterShow-nobody-" + uuid.uuid4().hex) is False


def test_second_guardian_asks_for_the_window(monkeypatch):
    calls = []
    monkeypatch.setattr(g, "_guardian_already_running", lambda: True)
    monkeypatch.setattr(g, "ask_running_app_to_show", lambda: calls.append("show") or True)
    assert g.run(["run_utter.py"], popen=lambda *a, **k: pytest.fail("must not start a 2nd app")) == 0
    assert calls == ["show"]
