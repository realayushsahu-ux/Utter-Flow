"""Guardian restarts Utter when it closes by itself, and stops when the user quits."""
from utter import guardian as g


class FakeProc:
    def __init__(self, code):
        self.code = code

    def wait(self):
        return self.code


def _runner(codes):
    calls = []

    def popen(cmd, **kw):
        calls.append(list(cmd))
        return FakeProc(codes[len(calls) - 1])
    return popen, calls


def _run(monkeypatch, codes):
    monkeypatch.setattr(g, "_guardian_already_running", lambda: False)
    monkeypatch.setattr(g, "_log", lambda m: None)
    popen, calls = _runner(codes)
    code = g.run(["run_utter.py"], popen=popen, sleep=lambda s: None)
    return code, calls


def test_user_quit_stops_guardian(monkeypatch):
    code, calls = _run(monkeypatch, [0])
    assert code == 0 and len(calls) == 1


def test_crash_is_restarted_minimized(monkeypatch):
    code, calls = _run(monkeypatch, [1, 3221225477, 0])     # error, native crash, then user quits
    assert code == 0 and len(calls) == 3
    assert "--child" in calls[0]
    assert "--minimized" in calls[1]


def test_gives_up_when_it_keeps_crashing(monkeypatch):
    code, calls = _run(monkeypatch, [1] * 20)
    assert code == 1
    assert len(calls) == g.MAX_RESTARTS + 1


def test_child_command_passes_flags_once():
    cmd = g.child_command(["run_utter.py", "--minimized", "--child"])
    assert cmd.count("--child") == 1 and cmd[-1] == "--minimized"


def test_should_restart_forgets_old_crashes():
    recent = [0.0] * g.MAX_RESTARTS                 # lots of crashes long ago
    assert g.should_restart(1, recent, now=g.WINDOW + 1) is True
    assert g.should_restart(0, [], now=1) is False
