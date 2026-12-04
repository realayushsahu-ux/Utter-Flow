"""The floating pill at the bottom of the screen (never steals focus)."""
from __future__ import annotations

import ctypes
import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QWidget

W, H = 420, 84
N_BARS = 15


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
        self.levels = [0.0] * N_BARS
        self._level = 0.0
        self.hover = False
        self.cur_w, self.cur_h = 40.0, 8.0
        self.t_start = 0.0
        self._timer = QTimer(self, interval=16, timeout=self._tick)
        self._timer.start()
        self._msg_timer = QTimer(self, singleShot=True, timeout=lambda: self.set_state("idle"))
        self._place()
        self.show()
        self._no_activate()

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
        g = QApplication.primaryScreen().availableGeometry()
        self.move(g.center().x() - W // 2, g.bottom() - H - 4)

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
        self.update()

    def flash(self, text: str, kind: str = "info", ms: int = 2200) -> None:
        self.message, self.msg_kind = text, kind
        self.state = "message"
        self._msg_timer.start(ms)

    # ---------------------------------------------------------------- geometry
    def _target(self) -> tuple[float, float]:
        if self.state == "idle":
            if not self.show_idle:
                return 0, 0
            return (196, 30) if self.hover else (42, 8)
        if self.state == "recording":
            return 128, 34
        if self.state == "locked":
            return 176, 36
        if self.state == "processing":
            return 92, 34
        if self.state == "message":
            fm = self.fontMetrics()
            return min(W - 10, fm.horizontalAdvance(self.message) + 46), 34
        return 0, 0

    def _pill(self) -> QRectF:
        return QRectF((W - self.cur_w) / 2, H - self.cur_h - 10, self.cur_w, self.cur_h)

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
        elif self.state == "processing":
            self._paint_dots(p, r)
        elif self.state == "message":
            color = {"error": QColor("#FF8A80"), "ok": QColor("#B9F6CA")}.get(self.msg_kind, QColor(235, 235, 240))
            p.setPen(color)
            p.drawText(r, Qt.AlignCenter, self.message)
        p.end()

    def _bar_rect(self, r: QRectF) -> QRectF:
        if self.state == "locked":
            return QRectF(r.x() + 36, r.y(), r.width() - 72, r.height())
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
