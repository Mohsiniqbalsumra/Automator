"""
Flow | Whisper  -  desktop UI clone (PyQt6)
==========================================

A pixel-faithful recreation of the reference design:
  * frameless window with a custom title strip (minimize / maximize / close)
  * warm cream sidebar with line-icon navigation items
  * rounded white content card on the right

The sidebar is COLLAPSIBLE: click the hamburger button on the left of the
title strip to open / close it.  When closed it animates down to an
icons-only rail (the text labels are hidden); when open it shows icon + text.

Run:
    pip install PyQt6
    python flow_whisper_ui.py
"""

import sys

from PyQt6.QtCore import (
    Qt, QSize, QByteArray, QPropertyAnimation, QEasingCurve, pyqtSignal,
)
from PyQt6.QtGui import QIcon, QPixmap, QPainter
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import (
    QApplication, QWidget, QFrame, QLabel, QPushButton,
    QHBoxLayout, QVBoxLayout, QSizeGrip,
)

# --------------------------------------------------------------------------- #
#  Palette / sizing                                                           #
# --------------------------------------------------------------------------- #
COL_TITLEBAR   = "#E9E8E6"
COL_SIDEBAR    = "#F4F2EC"
COL_MAIN_BG    = "#ECE8DE"
COL_CARD       = "#FCFBF8"
COL_CARD_LINE  = "#E7E3D9"
COL_SELECTED   = "#E7E0CC"
COL_HOVER      = "#ECE7D8"
COL_TEXT       = "#3C3A36"
COL_TEXT_MUTED = "#8A857B"
COL_SECTION    = "#A29C90"
COL_ICON       = "#4A4843"
COL_DIVIDER    = "#E0DBD0"

EXPANDED_W  = 204          # sidebar width when open
COLLAPSED_W = 64           # sidebar width when closed (icons only)
SIDE_PAD    = 8            # left/right padding inside the sidebar
TITLE_H     = 44           # height of the custom title strip

# --------------------------------------------------------------------------- #
#  Feather-style line icons (24x24 viewBox, stroked)                          #
# --------------------------------------------------------------------------- #
ICONS = {
    # audio-bars logo
    "logo": ('<line x1="4" y1="14" x2="4" y2="17"/>'
             '<line x1="8" y1="9"  x2="8" y2="17"/>'
             '<line x1="12" y1="5" x2="12" y2="17"/>'
             '<line x1="16" y1="11" x2="16" y2="17"/>'
             '<line x1="20" y1="8" x2="20" y2="17"/>'),
    # crosshair / target  -> TERMINATOR
    "target": ('<circle cx="12" cy="12" r="10"/>'
               '<circle cx="12" cy="12" r="6"/>'
               '<circle cx="12" cy="12" r="2"/>'),
    # refresh loop  -> GO WITH LOOP
    "loop": ('<polyline points="23 4 23 10 17 10"/>'
             '<polyline points="1 20 1 14 7 14"/>'
             '<path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>'),
    # swap arrows  -> BOTH
    "swap": ('<polyline points="17 1 21 5 17 9"/>'
             '<path d="M3 11V9a4 4 0 0 1 4-4h14"/>'
             '<polyline points="7 23 3 19 7 15"/>'
             '<path d="M21 13v2a4 4 0 0 1-4 4H3"/>'),
    # "Tt" text icon  -> LEARNIGN
    "type": ('<line x1="3" y1="7" x2="11" y2="7"/>'
             '<line x1="7" y1="7" x2="7" y2="18"/>'
             '<line x1="12.5" y1="11" x2="19" y2="11"/>'
             '<line x1="15.75" y1="11" x2="15.75" y2="18"/>'),
    # gear  -> Settings
    "settings": ('<circle cx="12" cy="12" r="3"/>'
                 '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 '
                 '2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 '
                 '1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 '
                 '1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 '
                 '1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 '
                 '1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 '
                 '2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 '
                 '2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 '
                 '0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 '
                 '1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/>'),
    # document  -> Terms
    "file": ('<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
             '<polyline points="14 2 14 8 20 8"/>'
             '<line x1="16" y1="13" x2="8" y2="13"/>'
             '<line x1="16" y1="17" x2="8" y2="17"/>'
             '<polyline points="10 9 9 9 8 9"/>'),
    # info circle  -> About / More info
    "info": ('<circle cx="12" cy="12" r="10"/>'
             '<line x1="12" y1="16" x2="12" y2="12"/>'
             '<line x1="12" y1="8" x2="12.01" y2="8"/>'),
    # hamburger  -> sidebar toggle
    "menu": ('<line x1="3" y1="12" x2="21" y2="12"/>'
             '<line x1="3" y1="6"  x2="21" y2="6"/>'
             '<line x1="3" y1="18" x2="21" y2="18"/>'),
    # window controls
    "min":   '<line x1="5" y1="12" x2="19" y2="12"/>',
    "max":   '<rect x="5" y="5" width="14" height="14" rx="1.5"/>',
    "close": ('<line x1="6" y1="6" x2="18" y2="18"/>'
              '<line x1="6" y1="18" x2="18" y2="6"/>'),
}


def svg_pixmap(inner: str, color: str, size: int = 20, stroke: float = 2.0) -> QPixmap:
    """Render a stroked SVG snippet to a crisp (2x) QPixmap of the given colour."""
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round">{inner}</svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    dpr = 2
    pm = QPixmap(size * dpr, size * dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    renderer.render(p)
    p.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def svg_icon(inner: str, color: str, size: int = 16, stroke: float = 1.7) -> QIcon:
    return QIcon(svg_pixmap(inner, color, size, stroke))


# --------------------------------------------------------------------------- #
#  Navigation item  (icon + label, collapsible)                               #
# --------------------------------------------------------------------------- #
class NavItem(QFrame):
    clicked = pyqtSignal()

    def __init__(self, icon_name, text, footer=False, clickable=True):
        super().__init__()
        self.setObjectName("NavItem")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._text = text
        self._clickable = clickable
        if clickable:
            self.setCursor(Qt.CursorShape.PointingHandCursor)

        icon_size = 18 if footer else 20
        self.setFixedHeight(30 if footer else 38)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 0, 10, 0)
        lay.setSpacing(12)

        icon_col = COL_TEXT_MUTED if footer else COL_ICON
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(icon_size, icon_size)
        self.icon_label.setStyleSheet("background: transparent;")
        self.icon_label.setPixmap(svg_pixmap(ICONS[icon_name], icon_col, icon_size))

        self.text_label = QLabel(text)
        self.text_label.setObjectName("FooterText" if footer else "NavText")
        self.text_label.setStyleSheet("background: transparent;")

        lay.addWidget(self.icon_label)
        lay.addWidget(self.text_label)
        lay.addStretch(1)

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
#  Sidebar                                                                     #
# --------------------------------------------------------------------------- #
class Sidebar(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("Sidebar")
        self.setMinimumWidth(EXPANDED_W)
        self.setMaximumWidth(EXPANDED_W)

        v = QVBoxLayout(self)
        v.setContentsMargins(SIDE_PAD, 12, SIDE_PAD, 12)
        v.setSpacing(3)

        # ---- logo --------------------------------------------------------- #
        self.logo = NavItem("logo", "", clickable=False)
        self.logo.setFixedHeight(46)
        self.logo.icon_label.setFixedSize(22, 22)
        self.logo.icon_label.setPixmap(svg_pixmap(ICONS["logo"], COL_TEXT, 22, 2.4))
        self.logo.text_label.setText('<span style="font-size:15px;"><b>Flow</b> | Whisper</span>')
        v.addWidget(self.logo)
        v.addSpacing(16)

        # ---- OPTIONS section --------------------------------------------- #
        self.options_lbl = QLabel("OPTIONS")
        self.options_lbl.setObjectName("SectionLabel")
        self.options_lbl.setContentsMargins(15, 0, 0, 4)
        v.addWidget(self.options_lbl)

        self.btn_terminator = self._nav(v, "target", "TERMINATOR")
        self.btn_loop       = self._nav(v, "loop",   "GO WITH LOOP")
        self.btn_both       = self._nav(v, "swap",   "BOTH")
        self.btn_learn      = self._nav(v, "type",   "LEARNIGN")
        v.addSpacing(6)
        self.btn_settings   = self._nav(v, "settings", "Settings")

        v.addStretch(1)

        # ---- divider + footer -------------------------------------------- #
        self.divider = QFrame()
        self.divider.setObjectName("Divider")
        self.divider.setFixedHeight(1)
        v.addWidget(self.divider)
        v.addSpacing(8)

        self.f_terms = self._nav(v, "file", "Terms and conditions", footer=True)
        self.f_about = self._nav(v, "info", "About", footer=True)
        self.f_more  = self._nav(v, "info", "More info", footer=True)

        # ---- selection group --------------------------------------------- #
        self._items = [
            self.logo, self.btn_terminator, self.btn_loop, self.btn_both,
            self.btn_learn, self.btn_settings, self.f_terms, self.f_about, self.f_more,
        ]
        self._group = [
            self.btn_terminator, self.btn_loop, self.btn_both,
            self.btn_learn, self.btn_settings,
        ]
        for b in self._group:
            b.clicked.connect(lambda x=b: self.select(x))
        self.select(self.btn_terminator)

    def _nav(self, layout, icon, text, footer=False):
        item = NavItem(icon, text, footer=footer)
        layout.addWidget(item)
        return item

    def select(self, item):
        for b in self._group:
            b.set_selected(b is item)

    def set_collapsed(self, collapsed: bool):
        self.options_lbl.setVisible(not collapsed)
        for it in self._items:
            it.set_collapsed(collapsed)


# --------------------------------------------------------------------------- #
#  Window-control buttons                                                      #
# --------------------------------------------------------------------------- #
class WinButton(QPushButton):
    def __init__(self, icon_name, close=False):
        super().__init__()
        self.setFixedSize(46, TITLE_H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._close = close
        self._icon_name = icon_name
        self._normal = svg_icon(ICONS[icon_name], COL_ICON, 15, 1.6)
        self._white  = svg_icon(ICONS[icon_name], "#FFFFFF", 15, 1.6)
        self.setIcon(self._normal)
        self.setIconSize(QSize(15, 15))
        self.setObjectName("CloseBtn" if close else "WinBtn")

    def set_icon_name(self, name):
        self._icon_name = name
        self._normal = svg_icon(ICONS[name], COL_ICON, 15, 1.6)
        self._white = svg_icon(ICONS[name], "#FFFFFF", 15, 1.6)
        self.setIcon(self._normal)

    def enterEvent(self, e):
        if self._close:
            self.setIcon(self._white)
        super().enterEvent(e)

    def leaveEvent(self, e):
        if self._close:
            self.setIcon(self._normal)
        super().leaveEvent(e)


# --------------------------------------------------------------------------- #
#  Title strip  (drag + window controls + sidebar toggle)                      #
# --------------------------------------------------------------------------- #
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
        self.toggle.setIcon(svg_icon(ICONS["menu"], COL_ICON, 18, 1.8))
        self.toggle.setIconSize(QSize(18, 18))
        self.toggle.setToolTip("Toggle sidebar")
        self.toggle.clicked.connect(on_toggle)

        self.btn_min   = WinButton("min")
        self.btn_max   = WinButton("max")
        self.btn_close = WinButton("close", close=True)
        self.btn_min.clicked.connect(self._win.showMinimized)
        self.btn_max.clicked.connect(self._toggle_max)
        self.btn_close.clicked.connect(self._win.close)

        lay.addWidget(self.toggle)
        lay.addStretch(1)
        lay.addWidget(self.btn_min)
        lay.addWidget(self.btn_max)
        lay.addWidget(self.btn_close)

    def _toggle_max(self):
        if self._win.isMaximized():
            self._win.showNormal()
            self.btn_max.set_icon_name("max")
        else:
            self._win.showMaximized()
            self.btn_max.set_icon_name("max")

    # ---- window dragging -------------------------------------------------- #
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and not self._win.isMaximized():
            self._drag = e.globalPosition().toPoint() - self._win.frameGeometry().topLeft()
            e.accept()

    def mouseMoveEvent(self, e):
        if self._drag is not None and e.buttons() & Qt.MouseButton.LeftButton:
            self._win.move(e.globalPosition().toPoint() - self._drag)
            e.accept()

    def mouseReleaseEvent(self, e):
        self._drag = None

    def mouseDoubleClickEvent(self, e):
        self._toggle_max()


# --------------------------------------------------------------------------- #
#  Main content area  (cream background + rounded white card)                  #
# --------------------------------------------------------------------------- #
class MainArea(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("MainArea")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 4, 16, 16)

        self.card = QFrame()
        self.card.setObjectName("Card")
        lay.addWidget(self.card)

        cl = QVBoxLayout(self.card)
        cl.setContentsMargins(18, 18, 18, 18)
        cl.addStretch(1)

        row = QHBoxLayout()
        row.addStretch(1)
        self.fab = QPushButton("?")
        self.fab.setObjectName("Fab")
        self.fab.setFixedSize(34, 34)
        self.fab.setCursor(Qt.CursorShape.PointingHandCursor)
        row.addWidget(self.fab)
        cl.addLayout(row)


# --------------------------------------------------------------------------- #
#  Main window                                                                 #
# --------------------------------------------------------------------------- #
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("MainWindow")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setWindowTitle("Flow | Whisper")
        self.resize(1024, 600)
        self.setMinimumSize(640, 420)

        self.collapsed = False

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # sidebar (full height)
        self.sidebar = Sidebar()

        # right column = title strip + content
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        self.titlebar = TitleBar(self, on_toggle=self.toggle_sidebar)
        self.main_area = MainArea()
        right.addWidget(self.titlebar)
        right.addWidget(self.main_area, 1)
        right_wrap = QWidget()
        right_wrap.setLayout(right)

        outer.addWidget(self.sidebar)
        outer.addWidget(right_wrap, 1)

        # resize grip (bottom-right) for the frameless window
        self.grip = QSizeGrip(self)
        self.grip.setFixedSize(16, 16)

        # collapse animation (min + max width kept in sync)
        self.anim_min = QPropertyAnimation(self.sidebar, b"minimumWidth")
        self.anim_max = QPropertyAnimation(self.sidebar, b"maximumWidth")
        for a in (self.anim_min, self.anim_max):
            a.setDuration(220)
            a.setEasingCurve(QEasingCurve.Type.InOutCubic)

    def toggle_sidebar(self):
        self.collapsed = not self.collapsed
        end = COLLAPSED_W if self.collapsed else EXPANDED_W
        start = self.sidebar.width()
        # hide labels on collapse immediately; reveal on expand as it widens
        self.sidebar.set_collapsed(self.collapsed)
        for a in (self.anim_min, self.anim_max):
            a.stop()
            a.setStartValue(start)
            a.setEndValue(end)
            a.start()

    def resizeEvent(self, e):
        self.grip.move(self.width() - self.grip.width() - 2,
                       self.height() - self.grip.height() - 2)
        super().resizeEvent(e)


# --------------------------------------------------------------------------- #
#  Stylesheet                                                                  #
# --------------------------------------------------------------------------- #
STYLE = f"""
* {{ font-family: "Segoe UI", "Inter", sans-serif; }}

#MainWindow {{ background: {COL_MAIN_BG}; }}
#Sidebar   {{ background: {COL_SIDEBAR}; }}
#TitleBar  {{ background: {COL_TITLEBAR}; }}
#MainArea  {{ background: {COL_MAIN_BG}; }}

#Card {{
    background: {COL_CARD};
    border: 1px solid {COL_CARD_LINE};
    border-radius: 14px;
}}

#SectionLabel {{
    color: {COL_SECTION};
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1.5px;
}}
QLabel#NavText    {{ color: {COL_TEXT};       font-size: 13px; }}
QLabel#FooterText {{ color: {COL_TEXT_MUTED}; font-size: 12px; }}

#Divider {{ background: {COL_DIVIDER}; border: none; }}

NavItem {{ background: transparent; border-radius: 9px; }}
NavItem:hover {{ background: {COL_HOVER}; }}
NavItem[selected="true"] {{ background: {COL_SELECTED}; }}

QPushButton#WinBtn, QPushButton#ToggleBtn {{
    background: transparent; border: none;
}}
QPushButton#ToggleBtn {{ border-radius: 6px; }}
QPushButton#WinBtn:hover, QPushButton#ToggleBtn:hover {{
    background: rgba(0, 0, 0, 0.06);
}}
QPushButton#CloseBtn {{ background: transparent; border: none; }}
QPushButton#CloseBtn:hover {{ background: #E81123; }}

QPushButton#Fab {{
    background: #F1EEE7;
    color: #BBB5A8;
    border: none;
    border-radius: 17px;
    font-size: 16px;
}}
QPushButton#Fab:hover {{ background: #E9E5DC; }}

QSizeGrip {{ background: transparent; }}
"""


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    win = MainWindow()
    win.show()
    # centre on screen
    scr = app.primaryScreen().availableGeometry()
    win.move((scr.width() - win.width()) // 2, (scr.height() - win.height()) // 2)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
