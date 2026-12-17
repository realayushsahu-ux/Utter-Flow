"""Guardian: keeps Utter running.

It starts the real app as a child process. If the app closes by itself (crash, freeze killed by
Windows, unexpected error), the guardian starts it again within a few seconds. If you choose
"Quit Utter" from the tray, the app exits with code 0 and the guardian stops too.
If the app keeps dying straight away, the guardian gives up after a few tries so it never loops forever.
"""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

CHILD_FLAG = "--child"
MAX_RESTARTS = 5          # within WINDOW seconds
WINDOW = 10 * 60
RESTART_DELAY = 3.0

_mutex = None


def _log(msg: str) -> None:
    try:
        d = Path(os.environ.get("APPDATA", Path.home())) / "Utter"
        d.mkdir(parents=True, exist_ok=True)
        with open(d / "utter.log", "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + "[guardian] " + msg + "\n")
    except Exception:
        pass


def _guardian_already_running() -> bool:
    global _mutex
    try:
        k = ctypes.windll.kernel32
        _mutex = k.CreateMutexW(None, False, "Local\\UtterGuardianSingleton")
        return k.GetLastError() == 183
    except Exception:
        return False


SHOW_SERVER = "UtterShowWindow"                 # QLocalServer name in the running app
SHOW_PIPE = r"\\.\pipe" + "\\" + SHOW_SERVER


def ask_running_app_to_show(pipe: str = SHOW_PIPE) -> bool:
    """Tell the Utter that is already running to bring its window to the front."""
    try:
        ctypes.windll.user32.AllowSetForegroundWindow(-1)   # let it come to the front
    except Exception:
        pass
    try:
        with open(pipe, "wb") as f:
            f.write(b"show\n")
        return True
    except OSError:
        return False


def child_command(argv: list[str]) -> list[str]:
    """Same program, plus --child. Works for the built Utter.exe and for `pythonw run_utter.py`."""
    extra = [a for a in argv[1:] if a != CHILD_FLAG]
    if getattr(sys, "frozen", False):
        return [sys.executable, CHILD_FLAG] + extra
    script = str(Path(argv[0]).resolve())
    return [sys.executable, script, CHILD_FLAG] + extra


def should_restart(exit_code: int, recent: list[float], now: float) -> bool:
    """Restart unless the user quit (code 0) or the app keeps crashing right away."""
    if exit_code == 0:
        return False
    recent[:] = [t for t in recent if now - t < WINDOW]
    return len(recent) < MAX_RESTARTS


def run(argv: list[str] | None = None, popen=subprocess.Popen, sleep=time.sleep) -> int:
    argv = list(argv if argv is not None else sys.argv)
    if _guardian_already_running():
        ask_running_app_to_show()      # clicking Utter again opens the window, like any app
        return 0
    cmd = child_command(argv)
    recent: list[float] = []
    while True:
        started = time.time()
        try:
            code = popen(cmd, close_fds=True).wait()
        except Exception as e:
            _log(f"could not start Utter: {e!r}")
            return 1
        if code == 0:
            return 0                                  # user chose Quit
        now = time.time()
        if not should_restart(code, recent, now):
            _log(f"Utter stopped (code {code}) {MAX_RESTARTS} times in {WINDOW // 60} min - giving up")
            return code
        recent.append(now)
        _log(f"Utter stopped unexpectedly (code {code}, ran {now - started:.0f}s) - restarting")
        sleep(RESTART_DELAY)
        if "--minimized" not in cmd:
            cmd.append("--minimized")                 # don't pop the window open on a restart
