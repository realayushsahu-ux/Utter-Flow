"""The floating pill at the bottom (or top) centre of the screen (never steals focus)."""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import math
import time
import uuid

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QWidget

W, H = 420, 84
N_BARS = 15
TIME_W = 38      # room for the elapsed-time counter in hands-free mode
SLEEP_GAP = 10.0     # seconds between 1.5 s watchdog ticks that means the PC was asleep
PAINT_STALE = 3.0    # no paint for this long while visible = Windows stopped drawing the pill


def elapsed_label(seconds: float) -> str:
    """'0:07', '1:23', '12:05' - how long hands-free recording has been running."""
    s = max(0, int(seconds))
    return f"{s // 60}:{s % 60:02d}"

# ---------------------------------------------------------------- virtual desktops
_vdm = None


def _on_current_desktop(hwnd: int) -> bool:
    """IVirtualDesktopManager::IsWindowOnCurrentVirtualDesktop (documented Windows API).
    Returns True when unsure, so a failure never hides the pill."""
    global _vdm
    try:
        if _vdm is None:
            ole = ctypes.windll.ole32
            ole.CoInitialize(None)
            clsid = ctypes.c_buffer(uuid.UUID("aa509086-5ca9-4c25-8f95-589d3c07b48a").bytes_le, 16)
            iid = ctypes.c_buffer(uuid.UUID("a5cd92ff-29be-454c-8d04-d82879fb3f1b").bytes_le, 16)
            p = ctypes.c_void_p()
            if ole.CoCreateInstance(clsid, None, 1 | 4, iid, ctypes.byref(p)) != 0 or not p.value:
                _vdm = False
                return True
            vtbl = ctypes.cast(ctypes.cast(p, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
            fn = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wt.HWND, ctypes.POINTER(wt.BOOL))(vtbl[3])
            _vdm = (p, fn)
        if not _vdm:
            return True
        p, fn = _vdm
        res = wt.BOOL(1)
        if fn(p, hwnd, ctypes.byref(res)) != 0:
            return True
        return bool(res.value)
    except Exception:
        return True


class Overlay(QWidget):
    stop_clicked = Signal()
    cancel_clicked = Signal()
    open_clicked = Signal()

    def __init__(self, hotkey_label: str = "Ctrl + Win") -> None:
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.setFixedSize(W, H)
        self.hotkey_label = hotkey_label
        self.state = "idle"        # idle | recording | locked | processing | message | hidden
        self.mode = "dictate"
        self.message = ""
        self.msg_kind = "info"
        self.show_idle = True
        self.position = "bottom"   # bottom | top
        self.levels = [0.0] * N_BARS
        self._level = 0.0
        self.hover = False
        self.cur_w, self.cur_h = 40.0, 8.0
        self.t_start = 0.0
        self._last_paint = self._last_guard = time.time()
        self._rebuilds_in_row = 0
        self.rebuilds = 0
        self._timer = QTimer(self, interval=16, timeout=self._tick)
        self._timer.start()
        self._msg_timer = QTimer(self, singleShot=True, timeout=lambda: self.set_state("idle"))
        self._place()
        self.show()
        self._no_activate()
        # watchdog: if anything hides or covers the pill, bring it back within ~1.5 s
        self._guard = QTimer(self, interval=1500, timeout=self._watchdog)
        self._guard.start()

    # ---------------------------------------------------------------- window
    def _no_activate(self) -> None:
        try:
            hwnd = int(self.winId())
            u = ctypes.windll.user32
            GWL_EXSTYLE, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW = -20, 0x08000000, 0x00000080
            u.SetWindowLongW(hwnd, GWL_EXSTYLE, u.GetWindowLongW(hwnd, GWL_EXSTYLE) | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW)
        except Exception:
            pass

    def _place(self) -> None:
        # the screen you're working on (mouse), not always the primary one
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        g = screen.availableGeometry()
        y = g.top() + 4 if self.position == "top" else g.bottom() - H - 4
        pos = QPoint(g.center().x() - W // 2, y)
        if self.pos() != pos:
            self.move(pos)

    def bring_to_front(self) -> None:
        """Make sure the pill is really on screen: shown, on this virtual desktop, above other windows.
        Windows sometimes drops 'always on top' windows behind others (fullscreen apps, other topmost
        windows, Explorer restarts, virtual-desktop switches), so we re-assert it."""
        try:
            if not self.isVisible():
                self.show()
                self._no_activate()
            hwnd = int(self.winId())
            if not _on_current_desktop(hwnd):
                self.hide()          # re-showing moves a window to the current virtual desktop
                self.show()
                self._no_activate()
            SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE, SWP_SHOWWINDOW = 0x1, 0x2, 0x10, 0x40
            ctypes.windll.user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0,   # -1 = HWND_TOPMOST
                                              SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE | SWP_SHOWWINDOW)
        except Exception:
            pass

    # ---------------------------------------------------------------- api
    def set_level(self, v: float) -> None:
        self._level = v

    def set_state(self, state: str, mode: str | None = None) -> None:
        self._msg_timer.stop()
        if mode:
            self.mode = mode
        if state in ("recording", "locked") and self.state not in ("recording", "locked"):
            self.t_start = time.time()
            self.levels = [0.0] * N_BARS
        self.state = state
        self._place()
        self.bring_to_front()
        self.update()

    def set_position(self, position: str) -> None:
        self.position = "top" if position == "top" else "bottom"
        self._place()
        self.update()

    def flash(self, text: str, kind: str = "info", ms: int = 2200) -> None:
        self.message, self.msg_kind = text, kind
        self.state = "message"
        self._place()
        self.bring_to_front()
        self._msg_timer.start(ms)

    def _watchdog(self) -> None:
        now = time.time()
        # A big gap between ticks means the PC was asleep / hibernated / locked.
        woke_up = now - self._last_guard > SLEEP_GAP
        self._last_guard = now
        if self.state == "idle" and not self.show_idle:
            return
        self._place()
        self.bring_to_front()
        # After sleep, lock or a display change, Windows can stop redrawing transparent windows:
        # the pill is "visible" but blank. Paints arrive every 16 ms normally, so a stale paint = broken.
        stale = now - self._last_paint > PAINT_STALE
        if woke_up or stale:
            # while the screen is locked/off paints stop too: after 3 tries, only retry every ~15 s
            if not woke_up and self._rebuilds_in_row >= 3 and self._rebuilds_in_row % 10:
                self._rebuilds_in_row += 1
                return
            self.rebuild_window(hard=stale and self._rebuilds_in_row > 0)
            self._rebuilds_in_row += 1
        else:
            self._rebuilds_in_row = 0

    def rebuild_window(self, hard: bool = False) -> None:
        """Re-create the pill's native window so Windows draws it again."""
        try:
            self.hide()
            if hard:                  # second try: throw away the native window completely
                self.destroy(True, True)
                self.create()
                self.setAttribute(Qt.WA_TranslucentBackground)
            self._place()
            self.show()
            self._no_activate()
            self.bring_to_front()
            self.repaint()
        except Exception:
            pass
        self.rebuilds += 1

    # ---------------------------------------------------------------- geometry
    def _target(self) -> tuple[float, float]:
        if self.state == "idle":
            if not self.show_idle:
                return 0, 0
            return (196, 30) if self.hover else (42, 8)
        if self.state == "recording":
            return 128, 34
        if self.state == "locked":
            return 176 + TIME_W, 36
        if self.state == "processing":
            return 92, 34
        if self.state == "message":
            fm = self.fontMetrics()
            return min(W - 10, fm.horizontalAdvance(self.message) + 46), 34
        return 0, 0

    def _pill(self) -> QRectF:
        y = 10 if self.position == "top" else H - self.cur_h - 10
        return QRectF((W - self.cur_w) / 2, y, self.cur_w, self.cur_h)

    def _tick(self) -> None:
        tw, th = self._target()
        self.cur_w += (tw - self.cur_w) * 0.28
        self.cur_h += (th - self.cur_h) * 0.28
        if self.state in ("recording", "locked"):
            target = self._level
            self.levels = self.levels[1:] + [self.levels[-1] * 0.45 + target * 0.55]
        self.update()

    # ---------------------------------------------------------------- paint
    def paintEvent(self, _e) -> None:
        self._last_paint = time.time()
        if self.cur_w < 2 or self.cur_h < 2:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self._pill()
        radius = r.height() / 2
        path = QPainterPath()
        path.addRoundedRect(r, radius, radius)

        idle_small = self.state == "idle" and not self.hover
        bg = QColor(20, 19, 27, 150 if idle_small else 245)
        p.fillPath(path, bg)
        p.setPen(QPen(QColor(255, 255, 255, 40 if idle_small else 30), 1))
        p.drawPath(path)
        if self.mode == "command" and self.state in ("recording", "locked", "processing"):
            p.setPen(QPen(QColor("#8B5CF6"), 1.6))
            p.drawPath(path)

        if self.cur_h < 20:
            p.end()
            return
        p.setClipPath(path)
        f = QFont("Segoe UI", 9)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)

        if self.state == "idle" and self.hover:
            p.setPen(QColor(235, 235, 240))
            p.drawText(r, Qt.AlignCenter, f"Hold {self.hotkey_label} to dictate")
        elif self.state in ("recording", "locked"):
            self._paint_bars(p, r)
            if self.state == "locked":
                self._paint_buttons(p, r)
                self._paint_elapsed(p, r)
        elif self.state == "processing":
            self._paint_dots(p, r)
        elif self.state == "message":
            color = {"error": QColor("#FF8A80"), "ok": QColor("#B9F6CA")}.get(self.msg_kind, QColor(235, 235, 240))
            p.setPen(color)
            p.drawText(r, Qt.AlignCenter, self.message)
        p.end()

    def _bar_rect(self, r: QRectF) -> QRectF:
        if self.state == "locked":
            return QRectF(r.x() + 36, r.y(), r.width() - 72 - TIME_W, r.height())
        return r.adjusted(16, 0, -16, 0)

    def _paint_bars(self, p: QPainter, r: QRectF) -> None:
        area = self._bar_rect(r)
        bw = 3.0
        gap = (area.width() - N_BARS * bw) / (N_BARS - 1)
        cy = area.center().y()
        grad = QLinearGradient(QPointF(area.left(), 0), QPointF(area.right(), 0))
        if self.mode == "command":
            grad.setColorAt(0, QColor("#C4B5FD")); grad.setColorAt(1, QColor("#8B5CF6"))
        else:
            grad.setColorAt(0, QColor("#FFFFFF")); grad.setColorAt(1, QColor("#E9E7F5"))
        p.setPen(Qt.NoPen)
        p.setBrush(grad)
        t = time.time()
        for i, lv in enumerate(self.levels):
            # gentle centre emphasis + idle shimmer so it never looks frozen
            shape = 0.55 + 0.45 * math.sin(math.pi * (i + 0.5) / N_BARS)
            shimmer = 0.06 * (1 + math.sin(t * 6 + i * 0.7))
            h = max(3.0, (area.height() - 14) * min(1.0, lv * shape * 1.25 + shimmer))
            x = area.left() + i * (bw + gap)
            p.drawRoundedRect(QRectF(x, cy - h / 2, bw, h), bw / 2, bw / 2)

    def _paint_elapsed(self, p: QPainter, r: QRectF) -> None:
        bars = self._bar_rect(r)
        area = QRectF(bars.right() + 2, r.top(), TIME_W - 4, r.height())
        f = QFont("Segoe UI", 8)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        p.setPen(QColor(235, 235, 240, 210))
        p.drawText(area, Qt.AlignCenter, elapsed_label(time.time() - self.t_start))

    def _btn_rects(self, r: QRectF) -> tuple[QRectF, QRectF]:
        d = r.height() - 12
        return (QRectF(r.left() + 6, r.top() + 6, d, d), QRectF(r.right() - 6 - d, r.top() + 6, d, d))

    def _paint_buttons(self, p: QPainter, r: QRectF) -> None:
        cancel, stop = self._btn_rects(r)
        p.setBrush(QColor(255, 255, 255, 28))
        p.setPen(Qt.NoPen)
        p.drawEllipse(cancel)
        pen = QPen(QColor(230, 230, 235), 1.6)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        c, k = cancel.center(), cancel.width() * 0.2
        p.drawLine(QPointF(c.x() - k, c.y() - k), QPointF(c.x() + k, c.y() + k))
        p.drawLine(QPointF(c.x() + k, c.y() - k), QPointF(c.x() - k, c.y() + k))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FF453A"))
        p.drawEllipse(stop)
        c, k = stop.center(), stop.width() * 0.17
        p.setBrush(QColor("white"))
        p.drawRoundedRect(QRectF(c.x() - k, c.y() - k, 2 * k, 2 * k), 1.5, 1.5)

    def _paint_dots(self, p: QPainter, r: QRectF) -> None:
        t = time.time()
        p.setPen(Qt.NoPen)
        for i in range(3):
            a = 0.35 + 0.65 * max(0.0, math.sin(t * 7 - i * 0.9))
            col = QColor("#C4B5FD") if self.mode == "command" else QColor(255, 255, 255)
            col.setAlphaF(a)
            p.setBrush(col)
            d = 6
            p.drawEllipse(QPointF(r.center().x() + (i - 1) * 13, r.center().y() - 2 * a + 1), d / 2, d / 2)

    # ---------------------------------------------------------------- mouse
    def _inside(self, pos) -> bool:
        return self._pill().adjusted(-6, -10, 6, 6).contains(QPointF(pos))

    def mouseMoveEvent(self, e) -> None:
        h = self.state == "idle" and self._inside(e.position())
        if h != self.hover:
            self.hover = h

    def leaveEvent(self, _e) -> None:
        self.hover = False

    def mousePressEvent(self, e) -> None:
        pos = e.position()
        if self.state == "locked":
            cancel, stop = self._btn_rects(self._pill())
            if cancel.adjusted(-4, -4, 4, 4).contains(pos):
                self.cancel_clicked.emit()
            elif stop.adjusted(-4, -4, 4, 4).contains(pos):
                self.stop_clicked.emit()
        elif self.state == "idle" and self._inside(pos):
            self.open_clicked.emit()
