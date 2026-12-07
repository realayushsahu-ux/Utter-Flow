"""Global push-to-talk hotkey with hands-free lock and command mode.

Hold  Ctrl+Win            -> dictate, release to insert
Hold  Ctrl+Win, tap Space -> hands-free (locked); press Ctrl+Win again to finish
Hold  Ctrl+Win+Alt        -> Command Mode (edit selected text by voice)
Esc while recording       -> cancel
Alt+Shift+Z               -> paste the last dictation again
"""
from __future__ import annotations

import ctypes
import threading
import time
from typing import Callable

import keyboard

_ALIASES = {
    "left windows": "windows", "right windows": "windows", "win": "windows", "cmd": "windows",
    "left ctrl": "ctrl", "right ctrl": "ctrl", "control": "ctrl",
    "left alt": "alt", "right alt": "alt", "alt gr": "alt",
    "left shift": "shift", "right shift": "shift",
}


def norm(name: str) -> str:
    name = (name or "").lower().strip()
    return _ALIASES.get(name, name)


def parse_combo(combo: str) -> frozenset:
    return frozenset(norm(k) for k in combo.split("+") if k.strip())


def mask_start_menu() -> None:
    """Tap an unassigned virtual key so releasing Win alone doesn't open the Start menu."""
    try:
        u = ctypes.windll.user32
        u.keybd_event(0xE8, 0, 0, 0)
        u.keybd_event(0xE8, 0, 2, 0)
    except Exception:
        pass


def wait_modifiers_released(timeout: float = 1.5) -> None:
    end = time.time() + timeout
    while time.time() < end:
        if not any(keyboard.is_pressed(k) for k in ("ctrl", "alt", "shift", "left windows", "right windows")):
            return
        time.sleep(0.02)


class HotkeyManager:
    MIN_HOLD = 0.25          # shorter presses are treated as accidental
    UPGRADE_WINDOW = 0.6     # time after Ctrl+Win in which adding Alt switches to Command Mode

    def __init__(self, on_start: Callable[[str], None], on_stop: Callable[[], None],
                 on_cancel: Callable[[], None], on_lock: Callable[[], None],
                 on_mode: Callable[[str], None],
                 on_repaste: Callable[[], None] | None = None) -> None:
        self.on_start, self.on_stop, self.on_cancel = on_start, on_stop, on_cancel
        self.on_lock, self.on_mode, self.on_repaste = on_lock, on_mode, on_repaste
        self._swallow_up: set[str] = set()   # key-ups to hide after we used the key-down
        self.pressed: set[str] = set()
        self.state = "idle"        # idle | hold | locked
        self.mode = "dictate"
        self.t0 = 0.0
        self.enabled = True
        self._hook = None
        self._lock = threading.RLock()
        self.configure("ctrl+windows", "space", "ctrl+windows+alt", "alt+shift+z")
        self.capture_cb: Callable[[str], None] | None = None   # for "record a new shortcut"

    def configure(self, dictate: str, handsfree: str, command: str, repaste: str = "") -> None:
        self.dictate = parse_combo(dictate)
        self.handsfree = norm(handsfree)
        self.command = parse_combo(command)
        self.repaste = parse_combo(repaste)

    def start(self) -> None:
        self._hook = keyboard.hook(self._on_event, suppress=True)

    def stop(self) -> None:
        if self._hook:
            keyboard.unhook(self._hook)
            self._hook = None

    # returns False to swallow the key event
    def _on_event(self, e) -> bool:
        try:
            return self._handle(e)
        except Exception:
            return True

    def _handle(self, e) -> bool:
        k = norm(e.name)
        down = e.event_type == keyboard.KEY_DOWN
        with self._lock:
            if self.capture_cb is not None:
                return self._capture(k, down)
            repeat = down and k in self.pressed      # held key auto-repeating
            if down:
                self.pressed.add(k)
            else:
                self.pressed.discard(k)
                if k in self._swallow_up:
                    self._swallow_up.discard(k)
                    return False
            if not self.enabled:
                return True

            if self.state == "idle":
                if (down and self.repaste and k in self.repaste and self.repaste == self.pressed
                        and self.on_repaste is not None):
                    if not repeat:
                        self.on_repaste()
                    self._swallow_up.add(k)
                    return False                      # don't type the "z"
                if down and self.command <= self.pressed:
                    self._begin("command")
                elif down and self.dictate <= self.pressed:
                    self._begin("dictate")
                return True

            if self.state == "hold":
                if down and k == "esc":
                    self._end(cancel=True)
                    return False
                if down and k == self.handsfree and self.dictate <= self.pressed:
                    self.state = "locked"
                    self.on_lock()
                    return False                      # don't type the space
                if (down and self.mode == "dictate" and self.command <= self.pressed
                        and time.time() - self.t0 < self.UPGRADE_WINDOW):
                    self.mode = "command"
                    self.on_mode("command")
                    return True
                active = self.command if self.mode == "command" else self.dictate
                if not down and k in active:
                    held = time.time() - self.t0
                    self._end(cancel=held < self.MIN_HOLD)
                return True

            if self.state == "locked":
                if down and k == "esc":
                    self._end(cancel=True)
                    return False
                if down and self.dictate <= self.pressed and k in self.dictate:
                    self._end(cancel=False)
                return True
        return True

    def _begin(self, mode: str) -> None:
        self.state, self.mode, self.t0 = "hold", mode, time.time()
        if "windows" in self.dictate:
            mask_start_menu()
        self.on_start(mode)

    def _end(self, cancel: bool) -> None:
        self.state = "idle"
        if "windows" in self.dictate:
            mask_start_menu()
        (self.on_cancel if cancel else self.on_stop)()

    # ------------------------------------------------------------ shortcut recorder
    def _capture(self, k: str, down: bool) -> bool:
        if down:
            self._cap = getattr(self, "_cap", set()) | {k}
            self.pressed.add(k)
        else:
            self.pressed.discard(k)
            if not self.pressed and getattr(self, "_cap", None):
                order = ["ctrl", "shift", "alt", "windows"]
                keys = sorted(self._cap, key=lambda x: (order.index(x) if x in order else 9, x))
                cb, self.capture_cb, self._cap = self.capture_cb, None, set()
                cb("+".join(keys))
        return False
