"""
Windows-clock-style flip time / timer picker — liquid-glass aesthetic.

FlipColumn   : one column (up chevron · big number · down chevron).
   Built around QSpinBox so user can ALSO type a number directly.
   Supports custom textFromValue/valueFromText for AM/PM-style columns.

FlipTimePicker: columns + colons.
   mode="duration" → HH : MM : SS   (use .seconds() / .set_seconds())
   mode="clock"    → HH : MM : AM/PM (use .hhmm() / .set_hhmm(), 24-h "HH:MM")
   mode="ms"       → MM : SS         (use .seconds() / .set_seconds())

Reference screenshots were Windows Alarms — we did NOT copy
sound/snooze/repeat-days. Those don't belong on the Terminator.
"""

from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame, QLabel, QPushButton, QSpinBox, QAbstractSpinBox,
    QHBoxLayout, QVBoxLayout,
)

from .icons import svg_icon


class _NoWheelSpinBox(QSpinBox):
    """QSpinBox that explicitly IGNORES the mouse wheel.  Arrows + typing
    only — accidental scroll changing a time/timer is bad UX."""

    def wheelEvent(self, e):  # noqa: N802
        e.ignore()


class _FlipSpinBox(_NoWheelSpinBox):
    """Big-numbered spin with hidden buttons + optional custom format.

    IMPORTANT: _fmt / _ifmt are assigned BEFORE super().__init__() — Qt's
    base ctor calls textFromValue() internally during setRange/setValue, and
    a Python exception (AttributeError) raised inside a virtual called from
    C++ access-violates on this PyQt6 build.  The overrides also use
    getattr defaults as belt-and-suspenders.
    """

    def __init__(self, lo: int, hi: int, wrap=True, fmt=None, ifmt=None):
        # Set custom-format fields BEFORE super().__init__() — Qt's QSpinBox
        # base ctor invokes textFromValue() before our setup line would run.
        self._fmt  = fmt  or (lambda v: f"{v:02d}")
        self._ifmt = ifmt
        super().__init__()
        self.setRange(lo, hi)
        self.setWrapping(wrap)
        self.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setObjectName("FlipSpin")
        self.setProperty("active", "false")

    # custom display + parsing -------------------------------------------- #
    def textFromValue(self, val):  # noqa: N802
        f = getattr(self, "_fmt", None)
        try:
            return (f or (lambda v: f"{v:02d}"))(val)
        except Exception:
            return f"{val:02d}"

    def valueFromText(self, text):  # noqa: N802
        t = (text or "").strip()
        ifmt = getattr(self, "_ifmt", None)
        if ifmt:
            try:
                return int(ifmt(t))
            except Exception:
                pass
        try:
            return max(self.minimum(), min(self.maximum(), int(t)))
        except Exception:
            return self.minimum()


class FlipColumn(QFrame):
    """Up chevron · big editable number · down chevron, with wheel + typing."""

    changed   = pyqtSignal()
    activated = pyqtSignal()

    def __init__(self, lo: int, hi: int, fmt=None, ifmt=None, wrap=True,
                 width=78, height=58):
        super().__init__()
        self.setObjectName("FlipCol")

        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        v.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        self.up = QPushButton()
        self.up.setObjectName("FlipChevron")
        self.up.setCursor(Qt.CursorShape.PointingHandCursor)
        self.up.setFixedSize(width - 14, 24)
        self.up.setIconSize(QSize(16, 16))
        self.up.clicked.connect(self._step_up)

        self.spin = _FlipSpinBox(lo, hi, wrap, fmt, ifmt)
        self.spin.setFixedSize(width, height)
        self.spin.valueChanged.connect(lambda _v: self.changed.emit())
        # any focus on the spin counts as activation (typing)
        self.spin.installEventFilter(self)

        self.down = QPushButton()
        self.down.setObjectName("FlipChevron")
        self.down.setCursor(Qt.CursorShape.PointingHandCursor)
        self.down.setFixedSize(width - 14, 24)
        self.down.setIconSize(QSize(16, 16))
        self.down.clicked.connect(self._step_down)

        v.addWidget(self.up,   0, Qt.AlignmentFlag.AlignHCenter)
        v.addWidget(self.spin, 0, Qt.AlignmentFlag.AlignHCenter)
        v.addWidget(self.down, 0, Qt.AlignmentFlag.AlignHCenter)

    def eventFilter(self, obj, ev):  # noqa: N802
        from PyQt6.QtCore import QEvent
        if obj is self.spin and ev.type() == QEvent.Type.FocusIn:
            self.activated.emit()
        return super().eventFilter(obj, ev)

    def wheelEvent(self, e):  # noqa: N802
        # explicit ignore even though _NoWheelSpinBox handles it inside
        e.ignore()

    # value ---------------------------------------------------------------- #
    def value(self) -> int:
        return self.spin.value()

    def set_value(self, v: int):
        self.spin.setValue(int(v))

    def _step_up(self):
        self.activated.emit()
        self.spin.stepBy(1)

    def _step_down(self):
        self.activated.emit()
        self.spin.stepBy(-1)

    # styling -------------------------------------------------------------- #
    def set_active(self, on: bool):
        self.spin.setProperty("active", "true" if on else "false")
        self.spin.style().unpolish(self.spin)
        self.spin.style().polish(self.spin)

    def set_chevron_color(self, color: str):
        self.up.setIcon(svg_icon("chevron_up", color, 16, 2.0))
        self.down.setIcon(svg_icon("chevron_down", color, 16, 2.0))


# --------------------------------------------------------------------------- #
def _parse_ampm(text: str) -> int:
    s = text.strip().upper()
    if s in ("A", "AM", "0"):
        return 0
    if s in ("P", "PM", "1"):
        return 1
    raise ValueError(s)


class FlipTimePicker(QFrame):
    """Columns + colons.  mode = 'duration' | 'clock' | 'ms'."""

    changed = pyqtSignal()

    def __init__(self, mode: str = "duration"):
        super().__init__()
        self.setObjectName("FlipCard")
        self.mode = mode
        self._p: dict = {}

        h = QHBoxLayout(self)
        h.setContentsMargins(20, 14, 20, 14)
        h.setSpacing(8)
        h.setAlignment(Qt.AlignmentFlag.AlignCenter)

        if mode == "clock":
            self.c_h  = FlipColumn(1, 12)
            self.c_m  = FlipColumn(0, 59)
            self.c_ap = FlipColumn(
                0, 1,
                fmt=lambda v: "AM" if v == 0 else "PM",
                ifmt=_parse_ampm,
            )
            self.cols = [self.c_h, self.c_m, self.c_ap]
        elif mode == "ms":
            self.c_m = FlipColumn(0, 59)
            self.c_s = FlipColumn(0, 59)
            self.cols = [self.c_m, self.c_s]
        else:  # duration
            self.c_h = FlipColumn(0, 23)
            self.c_m = FlipColumn(0, 59)
            self.c_s = FlipColumn(0, 59)
            self.cols = [self.c_h, self.c_m, self.c_s]

        for i, col in enumerate(self.cols):
            if i:
                lbl = QLabel(":")
                lbl.setObjectName("FlipColon")
                lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                h.addWidget(lbl)
            h.addWidget(col)
            col.changed.connect(self.changed.emit)
            col.activated.connect(lambda c=col: self._activate(c))

        if self.cols:
            self.cols[0].set_active(True)

    def _activate(self, col: "FlipColumn"):
        for c in self.cols:
            c.set_active(c is col)

    # duration / ms (returns total seconds) -------------------------------- #
    def seconds(self) -> int:
        if self.mode == "ms":
            return self.c_m.value() * 60 + self.c_s.value()
        if self.mode == "duration":
            return self.c_h.value() * 3600 + self.c_m.value() * 60 + self.c_s.value()
        return 0

    def set_seconds(self, secs: int):
        secs = max(0, int(secs))
        if self.mode == "ms":
            self.c_m.set_value(secs // 60)
            self.c_s.set_value(secs % 60)
        elif self.mode == "duration":
            self.c_h.set_value(secs // 3600)
            self.c_m.set_value((secs % 3600) // 60)
            self.c_s.set_value(secs % 60)

    # clock (24-h "HH:MM") ------------------------------------------------- #
    def hhmm(self) -> str:
        h12 = self.c_h.value()
        pm = (self.c_ap.value() == 1)
        h24 = (h12 % 12) + (12 if pm else 0)
        return f"{h24:02d}:{self.c_m.value():02d}"

    def set_hhmm(self, s: str):
        try:
            hh, mm = (int(x) for x in s.split(":")[:2])
        except Exception:
            hh, mm = 23, 0
        pm = hh >= 12
        h12 = hh % 12 or 12
        self.c_h.set_value(h12)
        self.c_m.set_value(mm)
        self.c_ap.set_value(1 if pm else 0)

    # palette -------------------------------------------------------------- #
    def apply_palette(self, p: dict):
        self._p = p
        for c in self.cols:
            c.set_chevron_color(p.get("icon", "#888888"))


# --------------------------------------------------------------------------- #
class CompactFlipSpin(QFrame):
    """Compact one-column flip-style numeric input — sized to drop in where a
    small QSpinBox used to live (Loop intervals, etc.).  Number + suffix on
    the left, two stacked chevrons on the right.  Typing supported."""

    valueChanged = pyqtSignal(int)

    def __init__(self, lo: int, hi: int, value: int = 0, suffix: str = "",
                 wrap: bool = False, width: int = 96, height: int = 30):
        super().__init__()
        self.setObjectName("CompactFlip")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedSize(width, height)

        h = QHBoxLayout(self)
        h.setContentsMargins(8, 1, 4, 1)
        h.setSpacing(2)

        # Use _NoWheelSpinBox (with native setSuffix) — we don't need custom
        # textFromValue for these compact inputs.  Wheel events are ignored
        # globally: the user asked for arrows + typing only.
        self.spin = _NoWheelSpinBox()
        self.spin.setRange(lo, hi)
        self.spin.setWrapping(wrap)
        if suffix:
            self.spin.setSuffix(suffix)
        self.spin.setValue(int(value))
        self.spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin.setObjectName("CompactFlipSpin")
        self.spin.valueChanged.connect(self.valueChanged.emit)
        h.addWidget(self.spin, 1)

        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0); col.setSpacing(0)
        self.up = QPushButton(); self.up.setObjectName("CompactChev")
        self.up.setCursor(Qt.CursorShape.PointingHandCursor)
        self.up.setFixedSize(22, 13)
        self.up.setIconSize(QSize(10, 10))
        self.up.clicked.connect(self.spin.stepUp)
        self.down = QPushButton(); self.down.setObjectName("CompactChev")
        self.down.setCursor(Qt.CursorShape.PointingHandCursor)
        self.down.setFixedSize(22, 13)
        self.down.setIconSize(QSize(10, 10))
        self.down.clicked.connect(self.spin.stepDown)
        col.addWidget(self.up); col.addWidget(self.down)
        h.addLayout(col)

    def value(self) -> int:
        return self.spin.value()

    def setValue(self, v: int):  # noqa: N802 — match QSpinBox API
        self.spin.setValue(int(v))

    def set_chevron_color(self, color: str):
        self.up.setIcon(svg_icon("chevron_up", color, 10, 2.4))
        self.down.setIcon(svg_icon("chevron_down", color, 10, 2.4))

    def wheelEvent(self, e):  # noqa: N802
        e.ignore()
