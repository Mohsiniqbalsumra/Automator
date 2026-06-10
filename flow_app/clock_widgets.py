"""Premium analog clock and circular countdown ring — liquid-glass aesthetic."""

import math

from PyQt6.QtCore import Qt, QTimer, QTime, QRectF
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QFont,
    QRadialGradient, QLinearGradient, QConicalGradient,
)
from PyQt6.QtWidgets import QWidget


def _fmt(seconds: int) -> str:
    seconds = max(0, int(seconds))
    h, m, s = seconds // 3600, (seconds % 3600) // 60, seconds % 60
    if h:
        return f"{h}h {m:02d}m"
    if m:
        return f"{m}m {s:02d}s"
    return f"{s}s"


# ---------------------------------------------------------------------------
class AnalogClock(QWidget):
    """Custom-painted analog clock with a liquid-glass face."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(148, 148)
        self._p: dict = {}
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.start(1000)

    def apply_palette(self, p: dict):
        self._p = p
        self.update()

    def paintEvent(self, _):  # noqa: N802
        size = min(self.width(), self.height())
        side = size - 6

        qp = QPainter(self)
        qp.setRenderHint(QPainter.RenderHint.Antialiasing)
        qp.translate(self.width() / 2, self.height() / 2)
        # work in a virtual 200×200 space
        scale = side / 200.0
        qp.scale(scale, scale)

        accent = self._p.get("accent", "#E0782F")
        txt    = self._p.get("text", "#2E2C28")
        muted  = self._p.get("text_muted", "#7C766B")
        brd    = self._p.get("glass_border", "rgba(255,255,255,0.80)")

        R = 90

        # ── outer glow ──────────────────────────────────────────────────── #
        glow = QRadialGradient(0, 0, R + 14)
        glow.setColorAt(0.70, QColor(255, 255, 255, 30))
        glow.setColorAt(1.00, QColor(0, 0, 0, 0))
        qp.setPen(Qt.PenStyle.NoPen)
        qp.setBrush(glow)
        qp.drawEllipse(-R - 14, -R - 14, (R + 14) * 2, (R + 14) * 2)

        # ── glass face ──────────────────────────────────────────────────── #
        face = QRadialGradient(0, -R * 0.25, R)
        face.setColorAt(0.00, QColor(255, 255, 255, 55))
        face.setColorAt(0.60, QColor(255, 255, 255, 20))
        face.setColorAt(1.00, QColor(255, 255, 255, 8))
        pen = QPen(QColor(255, 255, 255, 70))
        pen.setWidthF(1.5)
        qp.setPen(pen)
        qp.setBrush(face)
        qp.drawEllipse(-R, -R, R * 2, R * 2)

        # ── tick marks ──────────────────────────────────────────────────── #
        for i in range(60):
            qp.save()
            qp.rotate(6.0 * i)
            if i % 5 == 0:
                pen = QPen(QColor(txt)); pen.setWidthF(2.5)
                qp.setPen(pen)
                qp.drawLine(0, -R + 2, 0, -R + 13)
            else:
                pen = QPen(QColor(muted)); pen.setWidthF(1.0)
                qp.setPen(pen)
                qp.drawLine(0, -R + 2, 0, -R + 7)
            qp.restore()

        # ── hands ───────────────────────────────────────────────────────── #
        t = QTime.currentTime()
        h12 = t.hour() % 12
        m   = t.minute()
        s   = t.second()

        # hour
        qp.save()
        qp.rotate(30.0 * h12 + 0.5 * m)
        pen = QPen(QColor(txt)); pen.setWidthF(5.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        qp.setPen(pen)
        qp.drawLine(0, 10, 0, -48)
        qp.restore()

        # minute
        qp.save()
        qp.rotate(6.0 * m + 0.1 * s)
        pen = QPen(QColor(txt)); pen.setWidthF(3.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        qp.setPen(pen)
        qp.drawLine(0, 12, 0, -66)
        qp.restore()

        # second
        qp.save()
        qp.rotate(6.0 * s)
        pen = QPen(QColor(accent)); pen.setWidthF(1.8)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        qp.setPen(pen)
        qp.drawLine(0, 18, 0, -72)
        qp.restore()

        # center cap
        qp.setPen(Qt.PenStyle.NoPen)
        qp.setBrush(QColor(accent))
        qp.drawEllipse(-5, -5, 10, 10)

        qp.end()


# ---------------------------------------------------------------------------
class CountdownRing(QWidget):
    """Circular arc progress ring showing remaining time."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(148, 148)
        self._total     = 0
        self._remaining = 0
        self._armed     = False
        self._p: dict   = {}

    def set_time(self, total_secs: int, remaining_secs: int, armed: bool = True):
        self._total     = max(1, total_secs)
        self._remaining = max(0, remaining_secs)
        self._armed     = armed
        self.update()

    def apply_palette(self, p: dict):
        self._p = p
        self.update()

    def paintEvent(self, _):  # noqa: N802
        qp = QPainter(self)
        qp.setRenderHint(QPainter.RenderHint.Antialiasing)

        W, H   = self.width(), self.height()
        margin = 14
        ring   = QRectF(margin, margin, W - 2 * margin, H - 2 * margin)
        cx, cy = W / 2.0, H / 2.0
        r      = (W - 2 * margin) / 2.0

        accent = self._p.get("accent",     "#E0782F")
        accent2= self._p.get("accent_2",   "#F0954D")
        txt    = self._p.get("text",       "#2E2C28")
        muted  = self._p.get("text_muted", "#7C766B")
        track  = self._p.get("divider",    "rgba(0,0,0,0.12)")

        # ── track ring ──────────────────────────────────────────────────── #
        pen = QPen(QColor(muted) if not muted.startswith("rgba") else QColor(120, 120, 120, 50))
        pen.setWidthF(10)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        qp.setPen(pen)
        qp.setBrush(Qt.BrushStyle.NoBrush)
        qp.drawEllipse(ring)

        # ── progress arc ────────────────────────────────────────────────── #
        if self._armed and self._total > 0:
            frac = self._remaining / self._total
            span = int(360.0 * frac * 16)
            if span > 0:
                # gradient arc simulation via conical gradient
                grad = QConicalGradient(cx, cy, 90)
                grad.setColorAt(0.0,         QColor(accent2))
                grad.setColorAt(1.0 - frac,  QColor(accent))
                grad.setColorAt(1.0,         QColor(accent))
                pen = QPen(grad, 10)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                qp.setPen(pen)
                qp.drawArc(ring, 90 * 16, span)

        # ── centre text ─────────────────────────────────────────────────── #
        qp.setPen(QColor(txt))
        if self._armed:
            label = _fmt(self._remaining)
            f = QFont()
            f.setPixelSize(20)
            f.setWeight(QFont.Weight.Bold)
        else:
            label = "●"
            f = QFont()
            f.setPixelSize(24)
            qp.setPen(QColor(muted))
        qp.setFont(f)
        qp.drawText(QRectF(0, 0, W, H), Qt.AlignmentFlag.AlignCenter, label)

        qp.end()
