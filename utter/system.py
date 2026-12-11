"""Windows helpers: active app detection, text insertion, startup, single instance."""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import os
import sys
import time
import winreg
from pathlib import Path

import keyboard

from .hotkey import wait_modifiers_released

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# ------------------------------------------------------------------ active app
PERSONAL = {"whatsapp", "telegram", "signal", "messenger", "instagram", "discord", "snapchat"}
WORK = {"slack", "teams", "ms-teams", "zoom", "notion", "linear", "jira", "code", "cursor",
        "winword", "excel", "powerpnt", "onenote", "obsidian", "claude", "chatgpt"}
EMAIL = {"outlook", "olk", "thunderbird", "hxoutlook", "mailspring"}
TITLE_HINTS = [
    ("email", ("gmail", "outlook", "inbox", "proton mail", "yahoo mail")),
    ("personal", ("whatsapp", "telegram", "messenger", "instagram", "discord")),
    ("work", ("slack", "teams", "notion", "linear", "jira", "google docs", "github", "chatgpt", "claude")),
]


def active_app() -> tuple[str, str]:
    """(process name without .exe, window title)"""
    hwnd = user32.GetForegroundWindow()
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    name = ""
    h = kernel32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
    if h:
        size = wt.DWORD(1024)
        pbuf = ctypes.create_unicode_buffer(1024)
        if kernel32.QueryFullProcessImageNameW(h, 0, pbuf, ctypes.byref(size)):
            name = Path(pbuf.value).stem.lower()
        kernel32.CloseHandle(h)
    return name, buf.value


def categorize(proc: str, title: str, custom: dict | None = None) -> str:
    for cat, names in (custom or {}).items():   # the user's own app list wins
        if proc and proc in names:
            return cat
    t = title.lower()
    for cat, hints in TITLE_HINTS:          # browser tabs (Gmail in Chrome etc.)
        if any(h in t for h in hints):
            return cat
    if proc in EMAIL:
        return "email"
    if proc in PERSONAL:
        return "personal"
    if proc in WORK:
        return "work"
    return "other"


def friendly_app(proc: str, title: str) -> str:
    if proc in ("chrome", "msedge", "firefox", "brave", "opera", "arc") and " - " in title:
        return title.rsplit(" - ", 1)[0].split(" - ")[-1][:40]
    return proc.capitalize() if proc else "Unknown"


# ------------------------------------------------------------------ insert text
def paste_text(text: str, clipboard, restore: bool = True) -> None:
    """Insert text into the focused app via the clipboard (works everywhere, keeps unicode/Hindi)."""
    old = clipboard.mimeData()
    saved = None
    if restore and old is not None:
        from PySide6.QtCore import QMimeData
        saved = QMimeData()
        for f in old.formats():
            saved.setData(f, old.data(f))
    clipboard.setText(text)
    wait_modifiers_released()
    time.sleep(0.03)
    keyboard.send("ctrl+v")
    if saved is not None:
        from PySide6.QtCore import QTimer
        QTimer.singleShot(600, lambda: clipboard.setMimeData(saved))


def copy_selection(clipboard, app) -> str:
    wait_modifiers_released()
    sentinel = "⁣utter⁣"
    clipboard.setText(sentinel)
    keyboard.send("ctrl+c")
    end = time.time() + 0.6
    while time.time() < end:
        app.processEvents()
        t = clipboard.text()
        if t != sentinel:
            return t
        time.sleep(0.02)
    return ""


# ------------------------------------------------------------------ startup
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def startup_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --minimized'
    pyw = Path(sys.executable).with_name("pythonw.exe")
    root = Path(__file__).resolve().parent.parent
    return f'"{pyw}" "{root / "run_utter.py"}" --minimized'


def set_startup(enabled: bool) -> None:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enabled:
            winreg.SetValueEx(k, "Utter", 0, winreg.REG_SZ, startup_command())
        else:
            try:
                winreg.DeleteValue(k, "Utter")
            except FileNotFoundError:
                pass


# ------------------------------------------------------------------ microphone privacy
MIC_PRIVACY_URL = "ms-settings:privacy-microphone"
_MIC_CONSENT = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"
# (hive, subkey): whole-PC switch, "let apps use the mic", "let desktop apps use the mic"
_MIC_KEYS = (
    (winreg.HKEY_LOCAL_MACHINE, _MIC_CONSENT),
    (winreg.HKEY_CURRENT_USER, _MIC_CONSENT),
    (winreg.HKEY_CURRENT_USER, _MIC_CONSENT + r"\NonPackaged"),
)


def _consent_value(hive, subkey: str) -> str | None:
    try:
        with winreg.OpenKey(hive, subkey) as k:
            value, _ = winreg.QueryValueEx(k, "Value")
        return str(value)
    except OSError:
        return None


def microphone_blocked(read=_consent_value) -> bool:
    """True when Windows privacy settings stop desktop apps like Utter from using the mic."""
    return any((read(hive, sub) or "").lower() == "deny" for hive, sub in _MIC_KEYS)


# ------------------------------------------------------------------ single instance
_mutex = None


def windows_appdata() -> str:
    """The user's real AppData\\Roaming folder as Windows knows it (ignores APPDATA overrides)."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            value, _ = winreg.QueryValueEx(k, "AppData")
        return os.path.expandvars(value)
    except OSError:
        return os.environ.get("APPDATA", "")


def is_real_profile(appdata: str | None = None, real: str | None = None) -> bool:
    """False when APPDATA points somewhere else (test runs, screenshots, temp profiles).
    Such a copy has no Groq key or history, so it must never run as the user's dictation app."""
    appdata = os.environ.get("APPDATA", "") if appdata is None else appdata
    real = windows_appdata() if real is None else real
    norm = lambda p: os.path.normcase(os.path.normpath(p)) if p else ""   # noqa: E731
    return bool(appdata) and norm(appdata) == norm(real)


def already_running() -> bool:
    global _mutex
    _mutex = kernel32.CreateMutexW(None, False, "Local\\UtterDictationSingleton")
    return kernel32.GetLastError() == 183  # ERROR_ALREADY_EXISTS


def set_app_id() -> None:
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Utter.Dictation.1")
    except Exception:
        pass
    os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
