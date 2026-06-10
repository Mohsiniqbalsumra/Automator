"""Reusable UI widgets: NavItem, Sidebar, TitleBar, window buttons, toggle switch."""

from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QPainter, QColor
from PyQt6.QtWidgets import (
    QFrame, QLabel, QPushButton, QCheckBox, QWidget, QHBoxLayout, QVBoxLayout,
)

from .icons import svg_pixmap, svg_icon

EXPANDED_W = 210
COLLAPSED_W = 64
SIDE_PAD = 8
TITLE_H = 44


# --------------------------------------------------------------------------- #
class NavItem(QFrame):
    clicked = pyqtSignal()

    def __init__(self, icon_name, text, footer=False, clickable=True):
        super().__init__()
        self.setObjectName("NavItem")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._text = text
        self._icon_name = icon_name
        self._footer = footer
        self._clickable = clickable
        self._icon_size = 18 if footer else 20
        if clickable:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(30 if footer else 38)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 0, 10, 0)
        lay.setSpacing(12)

        self.icon_label = QLabel()
        self.icon_label.setFixedSize(self._icon_size, self._icon_size)
        self.icon_label.setStyleSheet("background: transparent;")

        self.text_label = QLabel(text)
        self.text_label.setObjectName("FooterText" if footer else "NavText")

        lay.addWidget(self.icon_label)
        lay.addWidget(self.text_label)
        lay.addStretch(1)

    def apply_icon_color(self, color):
        self.icon_label.setPixmap(svg_pixmap(self._icon_name, color, self._icon_size))

    def mousePressEvent(self, e):
        if self._clickable and e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(e)

    def set_selected(self, val: bool):
        self.setProperty("selected", "true" if val else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def set_collapsed(self, collapsed: bool):
        self.text_label.setVisible(not collapsed)
        self.setToolTip(self._text if collapsed else "")


# --------------------------------------------------------------------------- #
class Sidebar(QFrame):
    navigate = pyqtSignal(str)         # emits the page key

    NAV = [
        ("terminator", "target",   "TERMINATOR"),
        ("loop",       "loop",     "GO WITH LOOP"),
        ("learning",   "activity", "LEARNING"),
        ("your_data",  "database", "YOUR DATA"),
        ("settings",   "settings", "Settings"),
    ]
    FOOTER = [
        ("terms", "file", "Terms and conditions"),
        ("about", "info", "About"),
        ("ai",    "chat", "Helper (AI)"),
    ]

    def __init__(self):
        super().__init__()
        self.setObjectName("Sidebar")
        self.setMinimumWidth(EXPANDED_W)
        self.setMaximumWidth(EXPANDED_W)
        self.items = {}

        v = QVBoxLayout(self)
        v.setContentsMargins(SIDE_PAD, 12, SIDE_PAD, 12)
        v.setSpacing(3)

        # logo
        self.logo = NavItem("logo", "", clickable=False)
        self.logo.setFixedHeight(46)
        self.logo.icon_label.setFixedSize(22, 22)
        self.logo._icon_size = 22
        self.logo.text_label.setText('<span style="font-size:15px;"><b>Automator</b></span>')
        v.addWidget(self.logo)
        v.addSpacing(16)

        self.options_lbl = QLabel("OPTIONS")
        self.options_lbl.setObjectName("SectionLabel")
        self.options_lbl.setContentsMargins(15, 0, 0, 4)
        v.addWidget(self.options_lbl)

        for key, icon, label in self.NAV:
            item = NavItem(icon, label)
            item.clicked.connect(lambda k=key: self._on_click(k))
            v.addWidget(item)
            self.items[key] = item
            if key == "learning":
                v.addSpacing(2)
            if key == "your_data":
                v.addSpacing(6)

        v.addStretch(1)

        self.divider = QFrame()
        self.divider.setObjectName("Divider")
        self.divider.setFixedHeight(1)
        v.addWidget(self.divider)
        v.addSpacing(8)

        for key, icon, label in self.FOOTER:
            item = NavItem(icon, label, footer=True)
            item.clicked.connect(lambda k=key: self._on_click(k))
            v.addWidget(item)
            self.items[key] = item

        self.select("terminator")

    def _on_click(self, key):
        self.select(key)
        self.navigate.emit(key)

    def select(self, key):
        for k, item in self.items.items():
            item.set_selected(k == key)

    def set_collapsed(self, collapsed: bool):
        self.options_lbl.setVisible(not collapsed)
        self.logo.set_collapsed(collapsed)
        for item in self.items.values():
            item.set_collapsed(collapsed)

    def recolor(self, p):
        self.logo.apply_icon_color(p["text"])
        for key, item in self.items.items():
            item.apply_icon_color(p["text_muted"] if item._footer else p["icon"])


# --------------------------------------------------------------------------- #
class WinButton(QPushButton):
    def __init__(self, icon_name, close=False):
        super().__init__()
        self.setFixedSize(46, TITLE_H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._close = close
        self._icon_name = icon_name
        self._color = "#4A4843"
        self.setObjectName("CloseBtn" if close else "WinBtn")
        self.setIconSize(QSize(15, 15))
        self._refresh()

    def _refresh(self):
        self.setIcon(svg_icon(self._icon_name, self._color, 15, 1.6))

    def set_color(self, color):
        self._color = color
        self._refresh()

    def set_icon_name(self, name):
        self._icon_name = name
        self._refresh()

    def enterEvent(self, e):
        if self._close:
            self.setIcon(svg_icon(self._icon_name, "#FFFFFF", 15, 1.6))
        super().enterEvent(e)

    def leaveEvent(self, e):
        if self._close:
            self._refresh()
        super().leaveEvent(e)


class TitleBar(QFrame):
    def __init__(self, window, on_toggle):
        super().__init__()
        self.setObjectName("TitleBar")
        self.setFixedHeight(TITLE_H)
        self._win = window
        self._drag = None

        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 0, 0, 0)
        lay.setSpacing(0)

        self.toggle = QPushButton()
        self.toggle.setObjectName("ToggleBtn")
        self.toggle.setFixedSize(40, 36)
        self.toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle.setIconSize(QSize(18, 18))
        self.toggle.setToolTip("Show / hide the sidebar")
        self.toggle.clicked.connect(on_toggle)

        self.btn_min = WinButton("min")
        self.btn_max = WinButton("max")
        self.btn_close = WinButton("close", close=True)
        self.btn_min.clicked.connect(self._win.showMinimized)
        self.btn_max.clicked.connect(self._toggle_max)
        self.btn_close.clicked.connect(self._win.close)

        lay.addWidget(self.toggle)
        lay.addStretch(1)
        lay.addWidget(self.btn_min)
        lay.addWidget(self.btn_max)
        lay.addWidget(self.btn_close)

    def recolor(self, p):
        self.toggle.setIcon(svg_icon("menu", p["icon"], 18, 1.8))
        for b in (self.btn_min, self.btn_max, self.btn_close):
            b.set_color(p["icon"])

    def _toggle_max(self):
        """Custom maximize: resize to the screen work area so the taskbar stays
        visible (a frameless showMaximized() covers the whole monitor)."""
        from PyQt6.QtWidgets import QApplication
        win = self._win
        if win.isMaximized():                       # real maximize (e.g. snap)
            win._custom_maxed = False
            win.showNormal()
            self.btn_max.set_icon_name("max")
        elif getattr(win, "_custom_maxed", False):  # restore our custom maximize
            win._custom_maxed = False
            geo = getattr(win, "_restore_geom", None)
            if geo is not None:
                win.setGeometry(geo)
            self.btn_max.set_icon_name("max")
        else:                                        # maximize to work area
            win._restore_geom = win.geometry()
            scr = win.screen() or QApplication.primaryScreen()
            if scr is not None:
                win.setGeometry(scr.availableGeometry())
            win._custom_maxed = True
            self.btn_max.set_icon_name("restore")

    # window dragging
    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton:
            return
        win = self._win
        if win.isMaximized():
            return
        if getattr(win, "_custom_maxed", False):     # restore before dragging
            win._custom_maxed = False
            self.btn_max.set_icon_name("max")
            win.setGeometry(getattr(win, "_restore_geom", win.geometry()))
        self._drag = e.globalPosition().toPoint() - win.frameGeometry().topLeft()
        e.accept()

    def mouseMoveEvent(self, e):
        if self._drag is not None and e.buttons() & Qt.MouseButton.LeftButton:
            self._win.move(e.globalPosition().toPoint() - self._drag)
            e.accept()

    def mouseReleaseEvent(self, e):
        self._drag = None

    # NOTE: caption double-click → maximize is handled natively in
    # MainWindow.nativeEvent (WM_NCLBUTTONDBLCLK).  We deliberately do NOT add a
    # Qt mouseDoubleClickEvent here, or the toggle would fire twice (no-op).


# --------------------------------------------------------------------------- #
class CollapsibleSection(QFrame):
    """Glass-panel section with a clickable header that expands/collapses its body."""

    toggled = pyqtSignal(bool)

    def __init__(self, title: str, expanded: bool = False):
        super().__init__()
        self.setObjectName("Section")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 14, 18, 14)
        outer.setSpacing(0)

        # ── header row (chevron + title button, full-width clickable) ────── #
        hrow = QHBoxLayout()
        hrow.setContentsMargins(0, 0, 0, 0)
        hrow.setSpacing(8)
        self._chev_lbl = QLabel()
        self._chev_lbl.setFixedSize(16, 16)
        self._chev_color = "#888888"
        self.header = QPushButton(title)
        self.header.setObjectName("CollapseHeader")
        self.header.setCursor(Qt.CursorShape.PointingHandCursor)
        self.header.clicked.connect(self.toggle)
        hrow.addWidget(self._chev_lbl, 0, Qt.AlignmentFlag.AlignVCenter)
        hrow.addWidget(self.header, 1)
        outer.addLayout(hrow)

        # ── body (hidden when collapsed) ─────────────────────────────────── #
        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(0, 10, 0, 0)
        self.body_layout.setSpacing(10)
        outer.addWidget(self.body)

        self._expanded = expanded
        self.body.setVisible(expanded)
        self._refresh_chevron()

    def toggle(self):
        self.set_expanded(not self._expanded)

    def set_expanded(self, on: bool):
        self._expanded = on
        self.body.setVisible(on)
        self._refresh_chevron()
        self.toggled.emit(on)

    def _refresh_chevron(self):
        name = "chevron_down" if self._expanded else "chevron"
        self._chev_lbl.setPixmap(svg_pixmap(name, self._chev_color, 14, 2.2))

    def set_chevron_color(self, color: str):
        self._chev_color = color
        self._refresh_chevron()

    # convenience: forward add() to the body layout
    def add(self, w):
        self.body_layout.addWidget(w)

    def add_layout(self, lay):
        self.body_layout.addLayout(lay)


# --------------------------------------------------------------------------- #
class HotkeyRecorder(QPushButton):
    """Click → grab keyboard → record min-3 keys ending with a non-modifier."""

    captured = pyqtSignal(str)

    MOD_KEYS = {
        Qt.Key.Key_Control: "ctrl",
        Qt.Key.Key_Alt:     "alt",
        Qt.Key.Key_Shift:   "shift",
        Qt.Key.Key_Meta:    "win",
    }

    def __init__(self, current: str = ""):
        super().__init__()
        self.setObjectName("HotkeyRecorder")
        self.setProperty("recording", "false")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._combo = (current or "").lower().strip()
        self._recording = False
        self._buf: list = []     # list of key names in order
        self._refresh()
        self.clicked.connect(self._start_recording)

    # ---- public --------------------------------------------------------- #
    def text(self):
        return self._combo

    def set_combo(self, combo: str):
        self._combo = (combo or "").lower().strip()
        self._refresh()

    # ---- recording ------------------------------------------------------ #
    def _start_recording(self):
        if self._recording:
            return
        self._recording = True
        self._buf = []
        self.setProperty("recording", "true")
        self.style().unpolish(self); self.style().polish(self)
        self.setFocus()
        self.grabKeyboard()
        self._refresh()

    def _stop_recording(self, save: bool):
        if not self._recording:
            return
        self._recording = False
        self.releaseKeyboard()
        if save and self._is_committable(self._buf):
            self._combo = "+".join(self._buf)
            self.captured.emit(self._combo)
        self._buf = []
        self.setProperty("recording", "false")
        self.style().unpolish(self); self.style().polish(self)
        self._refresh()

    @staticmethod
    def _is_committable(buf):
        return (len(buf) >= 3) and (buf[-1] not in ("ctrl", "alt", "shift", "win"))

    def keyPressEvent(self, e):
        if not self._recording:
            super().keyPressEvent(e); return
        if e.key() == Qt.Key.Key_Escape:
            self._stop_recording(save=False); return
        name = self._key_name(e)
        if not name or name in self._buf:
            return
        self._buf.append(name)
        if self._is_committable(self._buf):
            self._stop_recording(save=True)
        else:
            self._refresh()

    def focusOutEvent(self, e):
        if self._recording:
            self._stop_recording(save=False)
        super().focusOutEvent(e)

    # ---- helpers -------------------------------------------------------- #
    SPECIAL_KEYS = {
        Qt.Key.Key_Plus:         "plus",
        Qt.Key.Key_Minus:        "minus",
        Qt.Key.Key_Equal:        "=",
        Qt.Key.Key_Space:        "space",
        Qt.Key.Key_Tab:          "tab",
        Qt.Key.Key_Backspace:    "backspace",
        Qt.Key.Key_Delete:       "delete",
        Qt.Key.Key_Insert:       "insert",
        Qt.Key.Key_Home:         "home",
        Qt.Key.Key_End:          "end",
        Qt.Key.Key_PageUp:       "pageup",
        Qt.Key.Key_PageDown:     "pagedown",
        Qt.Key.Key_Up:           "up",
        Qt.Key.Key_Down:         "down",
        Qt.Key.Key_Left:         "left",
        Qt.Key.Key_Right:        "right",
        Qt.Key.Key_QuoteLeft:    "`",
        Qt.Key.Key_Return:       "enter",
        Qt.Key.Key_Enter:        "enter",
        Qt.Key.Key_Slash:        "/",
        Qt.Key.Key_Backslash:    "\\",
        Qt.Key.Key_Period:       ".",
        Qt.Key.Key_Comma:        ",",
        Qt.Key.Key_Semicolon:    ";",
        Qt.Key.Key_Colon:        ";",
        Qt.Key.Key_BracketLeft:  "[",
        Qt.Key.Key_BracketRight: "]",
        Qt.Key.Key_BraceLeft:    "[",
        Qt.Key.Key_BraceRight:   "]",
        Qt.Key.Key_Apostrophe:   "'",
        Qt.Key.Key_QuoteDbl:     "'",
        Qt.Key.Key_AsciiTilde:   "`",
        Qt.Key.Key_NumLock:      "numlock",
        Qt.Key.Key_CapsLock:     "capslock",
        Qt.Key.Key_ScrollLock:   "scrolllock",
        Qt.Key.Key_Pause:        "pause",
        Qt.Key.Key_Print:        "printscreen",
        Qt.Key.Key_SysReq:       "printscreen",
        Qt.Key.Key_Asterisk:     "*",
        Qt.Key.Key_NumberSign:   "#",
    }

    def _key_name(self, e):
        k = e.key()
        if k in self.MOD_KEYS:
            return self.MOD_KEYS[k]
        if k in self.SPECIAL_KEYS:
            return self.SPECIAL_KEYS[k]
        # function keys F1–F24
        if Qt.Key.Key_F1 <= k <= Qt.Key.Key_F35:
            return f"f{k - Qt.Key.Key_F1 + 1}"
        # numpad — Qt sends Key_0..Key_9 with KeypadModifier set
        is_numpad = bool(e.modifiers() & Qt.KeyboardModifier.KeypadModifier)
        text = e.text().lower().strip()
        if text and text.isprintable():
            return f"num{text}" if (is_numpad and text.isdigit()) else text
        return None

    def _refresh(self):
        if self._recording:
            shown = "+".join(self._buf) if self._buf else ""
            self.setText(f"Recording…  {shown}  (need 3+, Esc cancels)")
        else:
            from .pages import pretty_combo  # late import (avoid cycles)
            self.setText(pretty_combo(self._combo) if self._combo else "Click to set shortcut")


# --------------------------------------------------------------------------- #
class ToggleSwitch(QCheckBox):
    """A small pill on/off switch (custom-painted)."""

    def __init__(self):
        super().__init__()
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(46, 26)
        self._on = "#B08D57"
        self._off = "#CFC9BC"
        self._knob = "#FFFFFF"

    def set_colors(self, on, off, knob):
        self._on, self._off, self._knob = on, off, knob
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self.rect().adjusted(1, 1, -1, -1)
        radius = r.height() / 2
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self._on if self.isChecked() else self._off))
        p.drawRoundedRect(r, radius, radius)
        d = r.height() - 6
        x = r.right() - d - 3 if self.isChecked() else r.left() + 3
        p.setBrush(QColor(self._knob))
        p.drawEllipse(x, r.top() + 3, d, d)
        p.end()
