"""Only the real profile may run Utter, and slow offline mode is announced."""
from types import SimpleNamespace

from utter import app as A
from utter import system


def test_real_profile_matches_ignoring_case_and_slashes():
    assert system.is_real_profile(r"C:\Users\demo\AppData\Roaming", "c:/users/demo/appdata/roaming/")


def test_temp_profile_is_not_real():
    assert not system.is_real_profile(r"C:\Temp\utter-tests-x", r"C:\Users\demo\AppData\Roaming")
    assert not system.is_real_profile("", r"C:\Users\demo\AppData\Roaming")


def test_main_refuses_a_temp_profile(monkeypatch):
    monkeypatch.setattr(A.system, "set_app_id", lambda: None)
    monkeypatch.setattr(A.system, "is_real_profile", lambda: False)
    monkeypatch.setattr(A.system, "already_running", lambda: (_ for _ in ()).throw(AssertionError("too far")))
    monkeypatch.setattr(A.sys, "argv", ["run_utter.py", "--child"])
    assert A.main() == 0


def _fake(monkeypatch, engine, key):
    monkeypatch.setattr(A.settings, "s", SimpleNamespace(engine=engine, groq_api_key=key))
    return SimpleNamespace(SLOW_NOTICE_EVERY=A.UtterApp.SLOW_NOTICE_EVERY)


def test_slow_notice_without_key_then_quiet_for_10_min(monkeypatch):
    me = _fake(monkeypatch, "groq", "")
    note = A.UtterApp._slow_mode_notice
    assert "Groq key" in note(me, 1000.0)
    assert note(me, 1000.0 + 60) == ""
    assert "Groq key" in note(me, 1000.0 + 601)


def test_no_slow_notice_with_key_or_offline_by_choice(monkeypatch):
    note = A.UtterApp._slow_mode_notice
    assert note(_fake(monkeypatch, "groq", "test-key-not-real"), 5.0) == ""
    assert note(_fake(monkeypatch, "local", ""), 5.0) == ""
