"""Utter controller: wires hotkeys -> mic -> speech engine -> cleanup -> paste."""
from __future__ import annotations

import sys
import threading
import time
import traceback

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import STARTED, __version__, ai, audio, formatter, system
from .config import APP_DIR, record_limit_seconds, settings
from .hotkey import HotkeyManager
from .store import History
from .timing import StageTimes
from .transcriber import Transcriber, is_hallucination, strip_trailing_hallucination
from .ui.logo import app_icon, tray_icon
from .ui.main_window import MainWindow, pretty_combo
from .ui.overlay import Overlay
from .ui import theme

LOG = APP_DIR / "utter.log"
LOG_MAX_BYTES = 1_000_000
JOIN_SECONDS = 60


def join_space(text: str, last: tuple | None, proc: str, now: float,
               window: float = JOIN_SECONDS) -> str:
    """Prefix a space when dictating again into the same app soon after the last paste,
    so consecutive sentences don't stick together. last = (proc, time, text) of that paste."""
    if not text or not last or not proc:
        return text
    last_proc, last_time, last_text = last
    if last_proc != proc or not (0 <= now - last_time <= window):
        return text
    if not last_text or last_text[-1].isspace() or text[0].isspace() or text[0] in ".,;:!?)]}'\"":
        return text
    return " " + text


def rotate_log(path=None, max_bytes: int = LOG_MAX_BYTES) -> bool:
    """When the log passes max_bytes, move it to utter.log.old (replacing the previous one)."""
    path = path or LOG
    try:
        if path.exists() and path.stat().st_size > max_bytes:
            path.replace(path.with_name(path.name + ".old"))
            return True
    except Exception:
        pass
    return False


CRASH_LOG = APP_DIR / "crash.log"
_crash_file = None


def install_crash_logging() -> None:
    """pythonw has no console, so a crash would vanish without a trace. Record it instead:
    Python errors go to utter.log, hard crashes (native faults) go to crash.log."""
    global _crash_file
    import faulthandler

    def hook(exc_type, exc, tb):
        log("UNHANDLED ERROR: " + "".join(traceback.format_exception(exc_type, exc, tb)))
    sys.excepthook = hook
    threading.excepthook = lambda a: hook(a.exc_type, a.exc_value, a.exc_traceback)
    try:
        _crash_file = open(CRASH_LOG, "a", encoding="utf-8")
        _crash_file.write(time.strftime("\n--- %Y-%m-%d %H:%M:%S Utter started\n"))
        _crash_file.flush()
        faulthandler.enable(_crash_file)
    except Exception:
        pass


def friendly_error(e: Exception) -> str:
    """Short pill message instead of a raw technical error."""
    status = getattr(e, "status", None)
    if status is None:
        status = getattr(getattr(e, "response", None), "status_code", None)
    if status == 401:
        return "Groq key is wrong - check Settings"
    if status == 429:
        return "Groq limit reached - try again soon"
    return str(e)[:80]


MIC_BLOCKED_MSG = "Mic blocked by Windows - allow it in Privacy settings"


def mic_error_message(blocked=None, opener=None) -> str:
    """Pill text when the mic can't open. If Windows privacy settings block it,
    open the microphone privacy page so the user can switch it on."""
    blocked = system.microphone_blocked() if blocked is None else blocked
    if not blocked:
        return "Microphone not available"
    opener = opener or QDesktopServices.openUrl
    try:
        opener(QUrl(system.MIC_PRIVACY_URL))
    except Exception:
        pass
    return MIC_BLOCKED_MSG


def open_log_folder(folder=None, opener=None) -> bool:
    """Open the folder holding utter.log in Explorer (creating it if needed)."""
    folder = folder or LOG.parent
    opener = opener or QDesktopServices.openUrl
    try:
        folder.mkdir(parents=True, exist_ok=True)
        return bool(opener(QUrl.fromLocalFile(str(folder))))
    except Exception:
        return False


def log(msg: str) -> None:
    try:
        rotate_log()
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except Exception:
        pass


def startup_message(started: float, now: float) -> str:
    """Log line for how long Utter took from launch until the event loop was running."""
    return f"startup took {max(0.0, now - started):.2f}s"


class Bridge(QObject):
    start = Signal(str)
    stop = Signal()
    cancel = Signal()
    lock = Signal()
    mode = Signal(str)
    repaste = Signal()
    done = Signal(dict)
    failed = Signal(str)
    model_ready = Signal(str)


class UtterApp:
    def __init__(self, qapp: QApplication, minimized: bool) -> None:
        self.qapp = qapp
        self.b = Bridge()
        self.history = History()
        self.timings = StageTimes()
        self.recorder = audio.Recorder()
        self.recorder.on_level = self.on_level
        self.transcriber = Transcriber()
        audio.ensure_sounds()

        self.overlay = Overlay(pretty_combo(settings.s.hotkey))
        self.overlay.show_idle = settings.s.show_idle_pill
        self.overlay.set_position(settings.s.pill_position)
        self.overlay.stop_clicked.connect(self._stop)
        self.overlay.cancel_clicked.connect(self._cancel)
        self.overlay.open_clicked.connect(self.show_window)

        self.hotkeys = HotkeyManager(
            on_start=self.b.start.emit, on_stop=self.b.stop.emit, on_cancel=self.b.cancel.emit,
            on_lock=self.b.lock.emit, on_mode=self.b.mode.emit, on_repaste=self.b.repaste.emit)
        self._apply_hotkeys()
        self.hotkeys.start()

        self.b.start.connect(self._start)
        self.b.stop.connect(self._stop)
        self.b.cancel.connect(self._cancel)
        self.b.lock.connect(self._lock)
        self.b.repaste.connect(self._repaste)
        self.b.mode.connect(lambda m: self.overlay.set_state(self.overlay.state, m))
        self.b.done.connect(self._done)
        self.b.failed.connect(self._failed)
        self.b.model_ready.connect(self._model_ready)

        self.window = MainWindow(self)
        self.window.settings_page.changed.connect(self._setting_changed)
        self._make_tray()
        self._listen_for_show_requests()

        self.mode = "dictate"
        self.ctx = ("", "", "other")
        self.busy = False
        self._last_paste = None   # (process, time, text) of the last dictation pasted
        self._last_text = ""      # last finished dictation, for the "paste again" shortcut
        self._limit = QTimer(singleShot=True, timeout=self._stop)
        self._idle_check = QTimer(interval=60_000, timeout=self._free_idle_model)
        self._idle_check.start()

        self._load_model()
        self._warm_mic()
        if not settings.s.onboarded:
            settings.s.onboarded = True
            settings.save()
            self.show_window()
            if not settings.s.groq_api_key:
                self.window.go(4)   # Settings: paste the free Groq key for instant speed
        elif not minimized:
            self.show_window()

    # ---------------------------------------------------------------- setup
    def _apply_hotkeys(self) -> None:
        s = settings.s
        self.hotkeys.configure(s.hotkey, s.handsfree_key, s.command_hotkey, s.repaste_hotkey)
        self.overlay.hotkey_label = pretty_combo(s.hotkey)

    def _load_model(self) -> None:
        if settings.s.engine == "groq" and settings.s.groq_api_key:
            # cloud mode: don't spend RAM on the local model; it loads only if we go offline
            self.b.model_ready.emit("Ready  ·  Groq cloud (fast)")
            return
        name = settings.s.local_model

        def work():
            try:
                self.b.model_ready.emit(f"Loading {name} model…")
                self.transcriber.load_local(name)
                hint = "" if settings.s.engine == "local" else "  ·  add a Groq key for instant speed"
                self.b.model_ready.emit(f"Ready  ·  {name} model on this PC{hint}")
            except Exception as e:
                log("model load failed: " + traceback.format_exc())
                self.b.model_ready.emit(f"Model failed to load: {e}")
        threading.Thread(target=work, daemon=True).start()

    def _free_idle_model(self) -> bool:
        """Groq mode only: release the offline fallback model after 15 min without using it."""
        s = settings.s
        if s.engine != "groq" or not s.groq_api_key or self.busy:
            return False
        if self.transcriber.unload_if_idle():
            log("freed the local model's memory after 15 min of Groq-only use")
            return True
        return False

    def _model_ready(self, text: str) -> None:
        self.window.set_status(text)
        self.tray.setToolTip("Utter - " + text)

    def _setting_changed(self, key: str) -> None:
        s = settings.s
        if key in ("hotkey", "command_hotkey", "handsfree_key", "repaste_hotkey"):
            self._apply_hotkeys()
            self.window.home.refresh()
        elif key == "show_idle_pill":
            self.overlay.show_idle = s.show_idle_pill
        elif key == "pill_position":
            self.overlay.set_position(s.pill_position)
        elif key in ("local_model", "engine", "groq_api_key"):
            self._load_model()
        elif key in ("instant_start", "mic_device"):
            self._warm_mic()
        elif key == "launch_at_startup":
            try:
                system.set_startup(s.launch_at_startup)
            except Exception as e:
                log(f"startup toggle failed: {e}")

    def _warm_mic(self) -> None:
        """Instant start: keep the mic open while idle (pre-roll); otherwise release it."""
        if self.recorder.active:
            return
        if not settings.s.instant_start:
            if self.recorder.warm_open:
                self.recorder.stop(discard=True)
            return
        try:
            self.recorder.warm(settings.s.mic_device)
        except Exception as e:
            log("mic warm-up failed: " + repr(e))

    def _make_tray(self) -> None:
        self.tray = QSystemTrayIcon(tray_icon(False))
        self.tray.setToolTip("Utter")
        m = QMenu()
        m.addAction("Open Utter", self.show_window)
        m.addSeparator()
        self.pause_action = m.addAction("Pause Utter", self._toggle_pause)
        m.addAction("Open log folder", lambda: open_log_folder())
        m.addSeparator()
        m.addAction("Quit Utter", self.quit)
        self.tray.setContextMenu(m)
        self.tray.activated.connect(lambda r: self.show_window() if r in (
            QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick) else None)
        self.tray.show()
        self._menu = m

    def _toggle_pause(self) -> None:
        self.hotkeys.enabled = not self.hotkeys.enabled
        self.pause_action.setText("Resume Utter" if not self.hotkeys.enabled else "Pause Utter")
        self.overlay.flash("Utter paused" if not self.hotkeys.enabled else "Utter is listening for your shortcut")

    def tray_hint(self) -> None:
        if not getattr(self, "_hinted", False):
            self._hinted = True
            self.tray.showMessage("Utter is still running",
                                  f"Hold {pretty_combo(settings.s.hotkey)} in any app to dictate.",
                                  app_icon(), 3500)

    def _listen_for_show_requests(self) -> None:
        """Opening Utter (shortcut, Start menu) while it already runs sends 'show' here."""
        from PySide6.QtNetwork import QLocalServer
        from .guardian import SHOW_SERVER
        self._show_server = QLocalServer()
        QLocalServer.removeServer(SHOW_SERVER)
        if not self._show_server.listen(SHOW_SERVER):
            log("show-window listener failed: " + self._show_server.errorString())
            return

        def on_connection():
            sock = self._show_server.nextPendingConnection()
            if sock is not None:
                sock.disconnected.connect(sock.deleteLater)
            self.show_window()
        self._show_server.newConnection.connect(on_connection)

    def show_window(self) -> None:
        if self.window.isMinimized():
            self.window.showNormal()
        self.window.show()
        self.window.raise_()
        self.window.activateWindow()
        self.window.home.refresh()

    def quit(self) -> None:
        self.hotkeys.stop()
        self.recorder.stop(discard=True)
        self.tray.hide()
        self.qapp.quit()

    # ---------------------------------------------------------------- flow
    def on_level(self, v: float) -> None:
        self.overlay.set_level(v)

    def _start(self, mode: str) -> None:
        if self.busy:
            self.overlay.flash("Still writing the last one…")
            self.hotkeys.state = "idle"
            return
        self.mode = mode
        proc, title = system.active_app()
        self.ctx = (proc, title, system.categorize(proc, title, settings.s.custom_apps))
        try:
            self.recorder.on_level = self.on_level
            self.recorder.start(settings.s.mic_device, preroll=settings.s.instant_start)
        except Exception as e:
            log("mic error: " + repr(e))
            self.hotkeys.state = "idle"
            self.overlay.flash(mic_error_message(), "error", 4000)
            if settings.s.sounds:
                audio.play("error")
            return
        if settings.s.sounds:
            audio.play("start")
        self.overlay.set_state("recording", mode)
        self.tray.setIcon(tray_icon(True))
        self._limit.start(record_limit_seconds(settings.s.max_record_minutes) * 1000)

    def _lock(self) -> None:
        if self.recorder.active:
            self.overlay.set_state("locked")
            if settings.s.sounds:
                audio.play("lock")

    def _repaste(self) -> None:
        if self.busy or self.recorder.active:
            return
        if not self._last_text:
            self.overlay.flash("Nothing to paste yet - dictate something first", "info", 2000)
            return
        try:
            system.paste_text(self._last_text, self.qapp.clipboard(), settings.s.restore_clipboard)
            self._last_paste = None
        except Exception as e:
            log("repaste error: " + repr(e))
            self.qapp.clipboard().setText(self._last_text)
            self.overlay.flash("Copied - press Ctrl+V to paste", "info", 3000)

    def _cancel(self) -> None:
        self._limit.stop()
        self.hotkeys.state = "idle"
        was = self.recorder.active
        self.recorder.stop(discard=True, keep_warm=settings.s.instant_start)
        self.tray.setIcon(tray_icon(False))
        if was:
            self.overlay.set_state("idle", "dictate")

    def _stop(self) -> None:
        self._limit.stop()
        self.hotkeys.state = "idle"
        if not self.recorder.active:
            return
        seconds = time.time() - self.recorder.started_at
        pcm = self.recorder.stop(keep_warm=settings.s.instant_start)
        self.tray.setIcon(tray_icon(False))
        if settings.s.sounds:
            audio.play("stop")
        self.overlay.set_state("processing")
        selected = ""
        if self.mode == "command":
            selected = system.copy_selection(self.qapp.clipboard(), self.qapp)
        self.busy = True
        mode, ctx = self.mode, self.ctx
        threading.Thread(target=self._process, args=(pcm, seconds, mode, ctx, selected), daemon=True).start()

    def _process(self, pcm, seconds, mode, ctx, selected) -> None:
        s = settings.s
        try:
            t0 = time.time()
            raw = self.transcriber.transcribe(pcm, s)
            t1 = time.time()
            if not raw or is_hallucination(raw, s):
                self.b.failed.emit("quiet")
                return
            raw = strip_trailing_hallucination(raw, seconds)
            ai_time = None   # seconds spent waiting on the AI, None when no AI call was made
            if s.roman_hindi and ai.has_devanagari(raw):
                ta = time.time()
                raw = ai.romanize(raw, s)
                ai_time = time.time() - ta
            style = s.styles.get(ctx[2], "formal")
            if mode == "command":
                if s.ai_provider == "ollama" and not ai.ollama_available():
                    raise RuntimeError("Command Mode needs AI - add a Groq key or start Ollama")
                ta = time.time()
                final = ai.command(raw, selected, s)
                ai_time = (ai_time or 0) + time.time() - ta
            else:
                final = formatter.format_text(raw, s, style)
                if (s.ai_polish and final and formatter.match_snippet(raw, s.snippets) is None
                        and not formatter.already_clean(raw)):
                    ta = time.time()
                    final = ai.polish(final, s, style)
                    ai_time = (ai_time or 0) + time.time() - ta
                    final = formatter.apply_style(formatter.apply_dictionary_case(final, s.dictionary), style)
            ai_log = f", ai {ai_time:.2f}s" if ai_time is not None else ""
            log(f"[{mode}] {ctx[0]} {seconds:.1f}s audio, stt {t1 - t0:.2f}s{ai_log}, total {time.time() - t0:.2f}s")
            self.b.done.emit({"raw": raw, "final": final, "seconds": seconds, "mode": mode,
                              "stt_time": t1 - t0, "ai_time": ai_time,
                              "app": system.friendly_app(ctx[0], ctx[1]), "proc": ctx[0],
                              "notice": self.transcriber.last_notice})
        except Exception as e:
            log("process error: " + traceback.format_exc())
            self.b.failed.emit(friendly_error(e))

    def _done(self, r: dict) -> None:
        self.busy = False
        text = r["final"]
        if not text:
            self.overlay.set_state("idle", "dictate")
            return
        self._last_text = text
        pasted = text
        if r["mode"] == "dictate":
            pasted = join_space(text, self._last_paste, r.get("proc", ""), time.time())
        self.timings.add("record", r.get("seconds"))
        self.timings.add("stt", r.get("stt_time"))
        self.timings.add("ai", r.get("ai_time"))
        if self.window.settings_page.take_dictation(text):   # Settings > Test dictation box
            self._last_paste = None
            self.overlay.set_state("idle", "dictate")
            self.history.add(r["app"], r["mode"], r["raw"], text, r["seconds"])
            return
        try:
            tp = time.time()
            system.paste_text(pasted, self.qapp.clipboard(), settings.s.restore_clipboard)
            self.timings.add("paste", time.time() - tp)
            self._last_paste = (r.get("proc", ""), time.time(), pasted) if r["mode"] == "dictate" else None
        except Exception as e:
            log("paste error: " + repr(e))
            self._last_paste = None
            self.qapp.clipboard().setText(text)
            self.overlay.flash("Copied - press Ctrl+V to paste", "info", 3000)
        else:
            notice = r.get("notice") or self._slow_mode_notice(time.time())
            if notice:
                self.overlay.flash(notice, "info", 3000)
            else:
                self.overlay.set_state("idle", "dictate")
        self.history.add(r["app"], r["mode"], r["raw"], text, r["seconds"])
        if self.window.isVisible() and self.window.stack.currentIndex() == 0:
            self.window.home.refresh()

    SLOW_NOTICE_EVERY = 10 * 60

    def _slow_mode_notice(self, now: float) -> str:
        """Tell the user (at most every 10 min) when dictation runs on the slow offline model
        only because no Groq key is set - otherwise it just feels mysteriously slow."""
        s = settings.s
        if s.engine != "groq" or s.groq_api_key:
            return ""
        if now - getattr(self, "_slow_notice_at", 0.0) < self.SLOW_NOTICE_EVERY:
            return ""
        self._slow_notice_at = now
        return "Slow offline mode - add your Groq key in Settings"

    def _failed(self, msg: str) -> None:
        self.busy = False
        if msg == "quiet":
            self.overlay.flash("Didn't catch that - try again", "info", 1800)
        else:
            self.overlay.flash(msg, "error", 3500)
            if settings.s.sounds:
                audio.play("error")


def main() -> int:
    if "--cwd" in sys.argv:
        import os
        os.chdir(sys.argv[sys.argv.index("--cwd") + 1])
    system.set_app_id()
    if not system.is_real_profile() and "--any-profile" not in sys.argv:
        # A copy started from a test/temp profile has no Groq key and would quietly take the
        # shortcut away from the real Utter (slow offline text, no history). Refuse to run.
        return 0
    if system.already_running():
        from .guardian import ask_running_app_to_show
        ask_running_app_to_show()
        return 0
    install_crash_logging()
    log(f"Utter {__version__} started")
    qapp = QApplication(sys.argv)
    qapp.aboutToQuit.connect(lambda: log("Utter closed normally"))
    qapp.setQuitOnLastWindowClosed(False)
    qapp.setApplicationName("Utter")
    qapp.setWindowIcon(app_icon())
    theme.apply(qapp)
    hints = qapp.styleHints()
    if hasattr(hints, "colorSchemeChanged"):   # switch live when Windows' app mode changes
        hints.colorSchemeChanged.connect(lambda _s: theme.apply(qapp))
    app = UtterApp(qapp, minimized="--minimized" in sys.argv)
    qapp._utter = app
    QTimer.singleShot(0, lambda: log(startup_message(STARTED, time.perf_counter())))
    QTimer.singleShot(15000, app.window.settings_page.check_for_updates)
    return qapp.exec()
