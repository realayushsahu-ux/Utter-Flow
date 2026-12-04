"""Utter logo: an ink squircle holding five sound bars that form a 'U' (tall-mid-short-mid-tall).

Drawn in code so it is crisp at every size (tray 16px -> installer 512px)."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPixmap

INK = QColor("#15131C")
CORAL = QColor("#FF7A59")
VIOLET = QColor("#8B5CF6")
BAR_HEIGHTS = [0.58, 0.40, 0.26, 0.40, 0.58]


def paint_mark(p: QPainter, rect: QRectF, background: bool = True, color: QColor | None = None) -> None:
    p.setRenderHint(QPainter.Antialiasing)
    s = min(rect.width(), rect.height())
    r = QRectF(rect.x() + (rect.width() - s) / 2, rect.y() + (rect.height() - s) / 2, s, s)
    if background:
        path = QPainterPath()
        path.addRoundedRect(r, s * 0.28, s * 0.28)
        p.fillPath(path, INK)
    grad = QLinearGradient(QPointF(r.left(), r.top()), QPointF(r.right(), r.bottom()))
    grad.setColorAt(0, CORAL)
    grad.setColorAt(1, VIOLET)
    p.setPen(Qt.NoPen)
    p.setBrush(color if color is not None else grad)
    n = len(BAR_HEIGHTS)
    area = s * (0.62 if background else 0.9)
    bw = area / (n * 1.4)
    gap = (area - n * bw) / (n - 1)
    x0 = r.center().x() - area / 2
    k = 1 if background else 1.3
    baseline = r.center().y() + s * max(BAR_HEIGHTS) * k / 2
    for i, h in enumerate(BAR_HEIGHTS):
        bh = max(bw, s * h * k)
        # bottom-aligned bars, tall-mid-short-mid-tall -> the tops trace a 'U'
        p.drawRoundedRect(QRectF(x0 + i * (bw + gap), baseline - bh, bw, bh), bw / 2, bw / 2)


def logo_pixmap(size: int = 256, background: bool = True) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    paint_mark(p, QRectF(0, 0, size, size), background)
    p.end()
    return pm


def app_icon() -> QIcon:
    icon = QIcon()
    for s in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        icon.addPixmap(logo_pixmap(s))
    return icon


def tray_icon(recording: bool = False) -> QIcon:
    if not recording:
        return app_icon()
    icon = QIcon()
    for s in (16, 24, 32, 48):
        pm = logo_pixmap(s)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor("#FF3B30"))
        p.setPen(QColor("white"))
        d = s * 0.42
        p.drawEllipse(QRectF(s - d - 0.5, 0.5, d, d))
        p.end()
        icon.addPixmap(pm)
    return icon
