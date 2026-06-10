"""Main application window: assembles the UI, system tray, hotkeys and routing."""

import os
import sys
import time
import atexit

# ---------------------------------------------------------------------------
# Pre-build the Windows MSG ctypes structure once at import time so nativeEvent
# doesn't recreate it on every message (and can never crash on a bad pointer).
# ---------------------------------------------------------------------------
if sys.platform == "win32":
    import ctypes
    import ctypes.wintypes as _wt

    class _WinMSG(ctypes.Structure):
        _fields_ = [
            ("hWnd",    _wt.HWND),
            ("message", _wt.UINT),
            ("wParam",  _wt.WPARAM),
            ("lParam",  _wt.LPARAM),
            ("time",    _wt.DWORD),
            ("ptX",     _wt.LONG),
            ("ptY",     _wt.LONG),
        ]
    _WinMSG_P = ctypes.POINTER(_WinMSG)
else:
    _WinMSG = None
    _WinMSG_P = None

from PyQt6.QtCore import Qt, QEvent, QRect, QPropertyAnimation, QEasingCurve, QTimer
from PyQt6.QtGui import QAction, QCursor
from PyQt6.QtWidgets import (
    QApplication, QWidget, QFrame, QLabel, QHBoxLayout, QVBoxLayout,
    QStackedWidget, QSystemTrayIcon, QMenu,
)

from .config import Config, APP_NAME, APP_ID, resolve_theme
from .assets import random_tray_icon, app_icon
from .icons import svg_icon
from .theme import palette, build_stylesheet
from .hotkeys import HotkeyManager
from .terminator import Terminator
from .loop_engine import LoopEngine
from .learning_engine import LearningEngine
from . import procutil
from .widgets import Sidebar, TitleBar, EXPANDED_W, COLLAPSED_W
from .pages import (
    TerminatorPage, LoopPage, LearningPage, YourDataPage, SettingsPage,
    TermsPage, AboutPage, AIHelperPage,
)

# sub-pages: keep parent item highlighted in the sidebar
PAGE_PARENT: dict = {}


class MainWindow(QWidget):
    def __init__(self, config: Config):
        super().__init__()
        self.config    = config
        self.collapsed = False
        self.safe      = os.environ.get("FLOW_SAFE") == "1"
        self._suspended: list = []

        # ---- terminator engine -------------------------------------------- #
        self.terminator = Terminator(config)
        self.terminator.message.connect(self._term_event)
        self.terminator.fired.connect(self._on_term_fired)
        atexit.register(self.resume_targets)

        # ---- loop engine (Go With Loop / Chrome) -------------------------- #
        self.loop_engine = LoopEngine(config)
        self.loop_engine.message.connect(
            lambda m: self.notify("Go With Loop", m, category="loop"))

        # ---- learning engine (records real input rhythm) ------------------ #
        self.learning_engine = LearningEngine(config)
        self.learning_engine.message.connect(
            lambda m: self.notify("Learning", m, category="learning"))

        # ---- window -------------------------------------------------------- #
        self.setObjectName("MainWindow")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setWindowTitle(APP_NAME)
        self.resize(1024, 600)
        self.setMinimumSize(720, 460)
        self.setWindowIcon(app_icon())

        # ---- layout skeleton ---------------------------------------------- #
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.navigate.connect(self.go_to)

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        self.titlebar = TitleBar(self, on_toggle=self.toggle_sidebar)
        self.stack    = QStackedWidget()
        self.stack.setObjectName("Content")

        self.status_bar = QFrame()
        self.status_bar.setObjectName("StatusBar")
        self.status_bar.setFixedHeight(26)
        sl = QHBoxLayout(self.status_bar)
        sl.setContentsMargins(14, 0, 14, 0)
        self.status = QLabel("Ready.")
        self.status.setObjectName("Muted")
        sl.addWidget(self.status)
        sl.addStretch(1)

        right.addWidget(self.titlebar)
        right.addWidget(self.stack, 1)
        right.addWidget(self.status_bar)
        right_wrap = QWidget()
        right_wrap.setObjectName("RightWrap")
        right_wrap.setLayout(right)

        outer.addWidget(self.sidebar)
        outer.addWidget(right_wrap, 1)

        # ---- pages --------------------------------------------------------- #
        self.pages: dict = {}
        self._add_page("terminator", TerminatorPage(config, self))
        self._add_page("loop",       LoopPage(config, self))
        self._add_page("learning",   LearningPage(config, self))
        self._add_page("your_data",  YourDataPage(config))
        self.settings_page = SettingsPage(config, self)
        self._add_page("settings", self.settings_page)
        self._add_page("terms",    TermsPage())
        self._add_page("about",    AboutPage(self))
        self._add_page("ai",       AIHelperPage(config, self))
        self.go_to("terminator")

        # ---- collapse animation ------------------------------------------- #
        # (No QSizeGrip — nativeEvent handles resize on all 8 edges/corners.
        #  QSizeGrip parented to a frameless window adds a native HWND child
        #  that conflicts with WM_NCCALCSIZE and triggers a DWM deadlock.)
        self.anim_min = QPropertyAnimation(self.sidebar, b"minimumWidth")
        self.anim_max = QPropertyAnimation(self.sidebar, b"maximumWidth")
        for a in (self.anim_min, self.anim_max):
            a.setDuration(220)
            a.setEasingCurve(QEasingCurve.Type.InOutCubic)

        # ---- theme, tray, hotkeys ----------------------------------------- #
        self.apply_theme()
        # Tray + hotkeys are set up in _on_first_show (scheduled by main()),
        # i.e. after show() returns. Window flags / native handle are stable
        # by then; doing it in __init__ raced the first paint.
        self.tray = None
        self.hotkeys = HotkeyManager()
        self.hotkeys.triggered.connect(self.on_hotkey)
        self.hotkeys.failed.connect(self.log)
        self._window_ready = False

    # ------------------------------------------------------------------ pages
    def _add_page(self, key: str, widget: QWidget):
        self.stack.addWidget(widget)
        self.pages[key] = widget

    def go_to(self, key: str):
        w = self.pages.get(key)
        if w is None:
            return
        self.stack.setCurrentWidget(w)
        self.sidebar.select(PAGE_PARENT.get(key, key))
        if hasattr(w, "on_show"):
            w.on_show()

    def open_dashboard(self, section=None, soft_stop=False):
        if soft_stop:
            self.soft_stop_targets()
        self.showNormal()
        self.raise_()
        self.activateWindow()
        if section:
            self.go_to(section)

    # ------------------------------------------------------------------ theme
    def apply_theme(self, theme=None):
        if theme:
            self.config.set(theme, "theme")
        pal_name = resolve_theme(self.config.get("theme", default="system"))
        p = palette(pal_name)
        self.setStyleSheet(build_stylesheet(p))
        self.sidebar.recolor(p)
        self.titlebar.recolor(p)
        for page in self.pages.values():
            if hasattr(page, "apply_palette"):
                page.apply_palette(p)

    # ------------------------------------------------------------------ tray
    def _setup_tray(self):
        if self.safe or not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(random_tray_icon(), self)
        self.tray.setToolTip(APP_NAME)
        menu = QMenu(self)       # parent=self so Qt never holds a dangling pointer
        self.tray_menu = menu   # keep Python reference alive (setContextMenu doesn't own it)
        act_show = QAction("Show dashboard", self)
        act_show.triggered.connect(lambda: self.open_dashboard(soft_stop=True))
        act_stop = QAction("Stop all actions", self)
        act_stop.triggered.connect(lambda: self.on_hotkey("stop_all"))
        act_quit = QAction("Quit", self)
        act_quit.triggered.connect(self.quit_app)
        menu.addAction(act_show)
        menu.addSeparator()
        menu.addAction(act_stop)
        menu.addSeparator()
        menu.addAction(act_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()

    def _tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.DoubleClick,
                      QSystemTrayIcon.ActivationReason.Trigger):
            self.open_dashboard(soft_stop=True)

    # ------------------------------------------------------------------ hotkeys
    def _on_first_show(self):
        """Called once on the first event-loop tick after show() returns.

        Tray and global hotkeys are created here (not in __init__) so the
        window's native handle is fully realised first.
        """
        if self._window_ready:
            return
        self._window_ready = True
        try:
            self._setup_tray()
        except Exception as ex:
            self.log(f"Tray setup failed: {ex}")
        if sys.platform == "win32" and not self.safe:
            try:
                self._setup_hotkeys()
            except Exception as ex:
                self.log(f"Hotkey setup failed: {ex}")

    def _setup_hotkeys(self):
        """Register global hotkeys – HWND is valid, window is fully shown."""
        self.hotkeys.set_hwnd(int(self.winId()))
        self.reload_hotkeys()
        if not self.hotkeys.available:
            self.log("Global hotkeys unavailable (RegisterHotKey failed).")

    def reload_hotkeys(self) -> bool:
        if self.safe:
            return False
        self.hotkeys.apply(self.config.get("hotkeys", default={}))
        return self.hotkeys.available

    def on_hotkey(self, action: str):
        handlers = {
            "terminator":     self.terminator.toggle,
            "loop":           self._start_loop,
            "learning_start": self._learn_start,
            "learning_stop":  self._learn_stop,
            "stop_all":       self._stop_all,
            "your_data":      lambda: self.open_dashboard("your_data", soft_stop=True),
            "show_dashboard": lambda: self.open_dashboard(None,        soft_stop=True),
        }
        fn = handlers.get(action)
        if fn:
            fn()

    # ------------------------------------------------------------------ terminator events
    def _term_event(self, msg: str):
        self.notify("Terminator", msg, category="terminator")

    def _on_term_fired(self):
        """Terminator force-phase completed – run the configured after-action."""
        self._run_after_action()

    # ------------------------------------------------------------------ after-action
    def _run_after_action(self):
        action = self.config.get("terminator", "after_action", default="none")
        if action == "none":
            return
        cmds = {
            "shutdown": "shutdown /s /f /t 5",
            "restart":  "shutdown /r /f /t 5",
            "sleep":    "rundll32.exe powrprof.dll,SetSuspendState 0,1,0",
            "logoff":   "shutdown /l /f",
        }
        cmd = cmds.get(action)
        if cmd:
            label = action.capitalize()
            self.notify("After action", f"{label} in 5 seconds…")
            os.system(cmd)

    # ------------------------------------------------------------------ loop / phase stubs
    def _start_loop(self):
        self.loop_engine.toggle()

    def _learn_start(self):
        self.learning_engine.start()

    def _learn_stop(self):
        self.learning_engine.stop()

    def _stop_all(self):
        self.terminator.disarm(msg=None)
        self.loop_engine.stop()
        self.learning_engine.stop()
        self.notify("Stopped", "All running actions were stopped.")

    # ------------------------------------------------------------------ suspend / resume
    def soft_stop_targets(self):
        targets   = self.config.get("terminator", "targets",   default=[])
        protected = self.config.get("terminator", "protected", default=[])
        if not targets:
            self.log("Dashboard opened (no target program to pause).")
            return
        paused = 0
        for p in procutil.find_target_processes(targets):
            try:
                name = p.name()
            except Exception:
                name = "?"
            if procutil.is_protected(name, protected):
                continue
            if procutil.suspend(p):
                self._suspended.append(p)
                paused += 1
        self.log(f"Paused {paused} target process(es) while the dashboard is open."
                 if paused else "Dashboard opened (target not running).")

    def resume_targets(self):
        resumed = 0
        for p in self._suspended:
            if procutil.resume(p):
                resumed += 1
        self._suspended = []
        if resumed:
            self.log(f"Resumed {resumed} paused process(es).")

    # ------------------------------------------------------------------ notify / log
    def notify(self, title: str, msg: str, category: str = None):
        self.log(f"{title} – {msg}")
        cfg = self.config.get("notifications", default={})
        if not cfg.get("enabled", True):
            return
        if category and not cfg.get(category, True):
            return
        title_out = cfg.get("custom_title")  or title
        msg_out   = cfg.get("custom_message") or msg
        duration  = int(cfg.get("duration_ms", 3000))
        if self.tray:
            self.tray.showMessage(title_out, msg_out,
                                  QSystemTrayIcon.MessageIcon.Information, duration)

    def log(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        self.status.setText(f"{ts}   {msg}")
        line = f"[{ts}] {msg}"
        try:
            print(line)
        except UnicodeEncodeError:
            print(line.encode("ascii", "replace").decode("ascii"))

    # ------------------------------------------------------------------ sidebar
    def toggle_sidebar(self):
        self.collapsed = not self.collapsed
        end   = COLLAPSED_W if self.collapsed else EXPANDED_W
        start = self.sidebar.width()
        self.sidebar.set_collapsed(self.collapsed)
        for a in (self.anim_min, self.anim_max):
            a.stop()
            a.setStartValue(start)
            a.setEndValue(end)
            a.start()

    # ------------------------------------------------------------------ native hit-test (snap / resize)
    def nativeEvent(self, eventType, message):
        """
        WM_HOTKEY    → dispatch to HotkeyManager
        WM_NCHITTEST → resize handles on all 8 edges/corners,
                       HTMAXBUTTON on max button (Windows 11 snap zones),
                       HTCAPTION on rest of title bar (Aero Snap drag),
                       HTCLIENT everywhere else

        CRITICAL: every unhandled path returns (False, 0) — NEVER
        `super().nativeEvent(...)`.  On PyQt6 6.11 / Python 3.14 calling the
        C++ base nativeEvent with the message voidptr access-violates the
        process during ShowWindow.  (False, 0) means "not handled, let Qt do
        its default", which is exactly what we want and is crash-safe.
        """
        NOT_HANDLED = (False, 0)

        if sys.platform != "win32" or eventType != b"windows_generic_MSG":
            return NOT_HANDLED

        # No custom handling until the window is fully shown (see _on_first_show).
        if not self._window_ready:
            return NOT_HANDLED

        addr = int(message)
        if addr == 0 or _WinMSG_P is None:
            return NOT_HANDLED

        try:
            native = ctypes.cast(addr, _WinMSG_P).contents
            msg_id = native.message

            WM_HOTKEY          = 0x0312
            WM_NCHITTEST       = 0x0084
            WM_NCLBUTTONDOWN   = 0x00A1
            WM_NCLBUTTONUP     = 0x00A2
            WM_NCLBUTTONDBLCLK = 0x00A3
            HTCLIENT = 1; HTCAPTION = 2; HTMAXBUTTON = 9
            HTLEFT = 10; HTRIGHT = 11; HTTOP = 12
            HTTOPLEFT = 13; HTTOPRIGHT = 14; HTBOTTOM = 15
            HTBOTTOMLEFT = 16; HTBOTTOMRIGHT = 17

            if msg_id == WM_HOTKEY:
                self.hotkeys.dispatch(native.wParam)
                return True, 0

            if msg_id == WM_NCLBUTTONDBLCLK and native.wParam == HTCAPTION:
                self.titlebar._toggle_max()
                return True, 0

            # The max button reports HTMAXBUTTON (so Win11 shows snap-on-hover),
            # which makes Windows swallow the click. Handle the click ourselves.
            if native.wParam == HTMAXBUTTON and msg_id in (WM_NCLBUTTONDOWN, WM_NCLBUTTONUP):
                if msg_id == WM_NCLBUTTONUP:
                    self.titlebar._toggle_max()
                return True, 0

            if msg_id == WM_NCHITTEST:
                pos = self.mapFromGlobal(QCursor.pos())
                px, py = pos.x(), pos.y()
                w, h = self.width(), self.height()
                B = 8   # resize border width in logical px

                if px < B and py < B:           return True, HTTOPLEFT
                if px >= w-B and py < B:        return True, HTTOPRIGHT
                if px < B and py >= h-B:        return True, HTBOTTOMLEFT
                if px >= w-B and py >= h-B:     return True, HTBOTTOMRIGHT
                if px < B:                      return True, HTLEFT
                if px >= w-B:                   return True, HTRIGHT
                if py < B:                      return True, HTTOP
                if py >= h-B:                   return True, HTBOTTOM

                tb = self.titlebar
                if py < tb.height():
                    for btn in (tb.toggle, tb.btn_min, tb.btn_close):
                        tl = btn.mapTo(self, btn.rect().topLeft())
                        if QRect(tl, btn.size()).contains(pos):
                            return True, HTCLIENT
                    tl = tb.btn_max.mapTo(self, tb.btn_max.rect().topLeft())
                    if QRect(tl, tb.btn_max.size()).contains(pos):
                        return True, HTMAXBUTTON
                    return True, HTCAPTION

                return True, HTCLIENT

        except Exception:
            pass

        return NOT_HANDLED

    # ------------------------------------------------------------------ window events
    def resizeEvent(self, e):
        super().resizeEvent(e)

    def changeEvent(self, e):
        if e.type() == QEvent.Type.WindowStateChange:
            if (self.isMinimized() and self.tray
                    and self.config.get("behavior", "minimize_to_tray", default=True)):
                self.resume_targets()
                QTimer.singleShot(0, self.hide)
        super().changeEvent(e)

    def closeEvent(self, e):
        if self.tray and self.config.get("behavior", "close_to_tray", default=True):
            e.ignore()
            self.resume_targets()
            self.hide()
            # Route through notify() so the master "Notifications: disabled"
            # switch silences this banner too (was bypassing it before).
            self.notify(
                APP_NAME,
                "Still running in the tray. Right-click the tray icon to quit.")
        else:
            self.quit_app()

    def quit_app(self):
        self.resume_targets()
        for stop_fn in (self.loop_engine.stop, self.learning_engine.stop):
            try:
                stop_fn()
            except Exception:
                pass
        try:
            self.hotkeys.clear()
        except Exception:
            pass
        if self.tray:
            self.tray.hide()
        QApplication.instance().quit()


# ---------------------------------------------------------------------------
def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    config = Config()
    win    = MainWindow(config)

    # Schedule post-show init (tray, hotkeys) for the first event-loop tick.
    # This always fires AFTER win.show() returns, even on the start-minimized path.
    QTimer.singleShot(0, win._on_first_show)

    start_min = (config.get("behavior", "start_minimized", default=False)
                 and QSystemTrayIcon.isSystemTrayAvailable()
                 and not win.safe)
    if start_min:
        win.log("Started minimized to tray.")
        # Tray is created by _on_first_show — defer welcome until it exists,
        # and route through win.notify() so the master "Notifications: disabled"
        # toggle silences it.
        def _tray_welcome():
            if win.tray:
                win.notify(APP_NAME,
                           "Running in the background. Press Ctrl+Alt+` to open.")
        QTimer.singleShot(50, _tray_welcome)
    else:
        win.show()
        # ── center on the screen the cursor is currently on (multi-monitor) ─ #
        screen = app.screenAt(QCursor.pos()) or app.primaryScreen()
        if screen:
            geom = screen.availableGeometry()
            win.move(
                geom.x() + (geom.width()  - win.width())  // 2,
                geom.y() + (geom.height() - win.height()) // 2,
            )

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
