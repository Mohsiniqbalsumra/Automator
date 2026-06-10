"""Dashboard content pages shown in the main card area."""

import os

from PyQt6.QtCore import Qt, QSize, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QFrame, QLabel, QPushButton, QLineEdit, QSpinBox, QComboBox,
    QCheckBox, QFileDialog, QScrollArea, QHBoxLayout, QVBoxLayout, QGridLayout,
    QDialog, QListWidget, QListWidgetItem, QMessageBox,
)

from .widgets import ToggleSwitch, CollapsibleSection, HotkeyRecorder
from .icons import svg_pixmap, svg_icon
from .config import set_launch_at_startup, APP_NAME
from .clock_widgets import AnalogClock, CountdownRing
from .clock_editor import FlipTimePicker, CompactFlipSpin
from .author import AUTHOR

CARD_ICON = "#B08D57"

HK_LABELS = {
    "terminator":     "Terminator (arm)",
    "loop":           "Go With Loop (start)",
    "your_data":      "Open Your Data",
    "learning_start": "Start learning",
    "learning_stop":  "Stop learning",
    "stop_all":       "Stop all actions",
    "show_dashboard": "Show dashboard",
}

LOOP_ACTIONS = [
    ("scroll_up",    "Scroll up"),    ("scroll_down",  "Scroll down"),
    ("scroll_left",  "Scroll left"),  ("scroll_right", "Scroll right"),
    ("change_tab",   "Change tab"),   ("open_tab",     "Open new tab"),
    ("close_tab",    "Close tab"),
]

AFTER_ACTIONS = [
    ("none",     "Nothing (keep running)"),
    ("shutdown", "Shut down the computer"),
    ("restart",  "Restart the computer"),
    ("sleep",    "Sleep / hibernate"),
    ("logoff",   "Log off current user"),
]


def pretty_combo(combo: str) -> str:
    nice = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "win": "Win",
            "plus": "+", "minus": "-"}
    out = []
    for part in combo.split("+"):
        part = part.strip()
        if not part:
            continue
        out.append(nice.get(part.lower(),
                             part.upper() if len(part) == 1 else part.capitalize()))
    return " + ".join(out)


def kbd(text):
    l = QLabel(text)
    l.setObjectName("Kbd")
    return l


def badge(text="COMING IN PHASE 3"):
    l = QLabel(text)
    l.setObjectName("Badge")
    return l


def body(text):
    l = QLabel(text)
    l.setObjectName("Body")
    l.setWordWrap(True)
    return l


def muted(text):
    l = QLabel(text)
    l.setObjectName("Muted")
    l.setWordWrap(True)
    return l


def section(title=""):
    frame = QFrame()
    frame.setObjectName("Section")
    v = QVBoxLayout(frame)
    v.setContentsMargins(18, 16, 18, 16)
    v.setSpacing(10)
    if title:
        t = QLabel(title)
        t.setObjectName("SectionTitle")
        v.addWidget(t)
    return frame, v


# ---------------------------------------------------------------------------
class _ToggleRow(QFrame):
    """One row of the LoopPage action grid:  [switch] [label]              [picker]
    The ENTIRE row is clickable — clicking anywhere (except on the picker)
    toggles the switch.  The picker keeps its own click handling so users can
    still tap the number / chevrons without flipping the toggle."""

    def __init__(self, label: str, switch, picker=None):
        super().__init__()
        self.setObjectName("ToggleRow")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._switch = switch
        self._picker = picker
        h = QHBoxLayout(self)
        h.setContentsMargins(10, 6, 10, 6)
        h.setSpacing(12)
        h.addWidget(switch)
        lbl = QLabel(label); lbl.setObjectName("Body")
        h.addWidget(lbl, 1)
        if picker is not None:
            h.addWidget(picker, 0, Qt.AlignmentFlag.AlignRight)

    def mousePressEvent(self, e):  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton:
            # Don't toggle if the click landed on the picker — it's an editor.
            if self._picker is None or not self._picker.geometry().contains(e.pos()):
                self._switch.toggle()
                e.accept()
                return
        super().mousePressEvent(e)


# ---------------------------------------------------------------------------
class Page(QWidget):
    def __init__(self, title, subtitle="", hotkey=None, back=None):
        super().__init__()
        self.setObjectName("Page")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        inner.setObjectName("Page")
        self.content = QVBoxLayout(inner)
        self.content.setContentsMargins(26, 22, 26, 24)
        self.content.setSpacing(16)
        scroll.setWidget(inner)
        root.addWidget(scroll)

        if back:
            b = QPushButton("  Back")
            b.setObjectName("Ghost")
            b.setIcon(svg_icon("back", CARD_ICON, 14, 1.8))
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(back)
            self.content.addWidget(b, alignment=Qt.AlignmentFlag.AlignLeft)

        head = QVBoxLayout()
        head.setSpacing(6)
        trow = QHBoxLayout()
        trow.setSpacing(10)
        tl = QLabel(title)
        tl.setObjectName("PageTitle")
        trow.addWidget(tl)
        if hotkey:
            trow.addWidget(kbd(hotkey))
        trow.addStretch(1)
        head.addLayout(trow)
        if subtitle:
            sl = QLabel(subtitle)
            sl.setObjectName("PageSubtitle")
            sl.setWordWrap(True)
            head.addWidget(sl)
        self.content.addLayout(head)

    def add(self, w):
        self.content.addWidget(w)

    def finish(self):
        self.content.addStretch(1)

    def on_show(self):
        pass


# ---------------------------------------------------------------------------
class OptionCard(QFrame):
    clicked = pyqtSignal()

    def __init__(self, icon_name, title, desc):
        super().__init__()
        self.setObjectName("OptionCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        h = QHBoxLayout(self)
        h.setContentsMargins(18, 16, 18, 16)
        h.setSpacing(14)
        self.icon = QLabel()
        self.icon.setFixedSize(26, 26)
        self.icon.setPixmap(svg_pixmap(icon_name, CARD_ICON, 26))
        col = QVBoxLayout()
        col.setSpacing(2)
        t = QLabel(title)
        t.setObjectName("SectionTitle")
        col.addWidget(t)
        col.addWidget(muted(desc))
        self.chev = QLabel()
        self.chev.setFixedSize(18, 18)
        self.chev.setPixmap(svg_pixmap("chevron", CARD_ICON, 18))
        h.addWidget(self.icon, 0, Qt.AlignmentFlag.AlignTop)
        h.addLayout(col, 1)
        h.addWidget(self.chev, 0, Qt.AlignmentFlag.AlignVCenter)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(e)


# ===========================================================================
#  INSTALLED-PROGRAM PICKER DIALOG
# ===========================================================================
class ProgramPickerDialog(QDialog):
    """
    Lists running processes + installed programs so the user can pick
    a target .exe without having to navigate the file system.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pick a program")
        self.setMinimumSize(560, 500)
        self._selected = None
        self._all_items: list = []

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(10)

        title = QLabel("Select a program to target")
        title.setObjectName("SectionTitle")
        lay.addWidget(title)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Search by name or path…")
        self._search.textChanged.connect(self._filter)
        lay.addWidget(self._search)

        self._list = QListWidget()
        self._list.itemDoubleClicked.connect(self._accept)
        lay.addWidget(self._list, 1)

        self._status = QLabel("Loading…")
        self._status.setObjectName("Muted")
        lay.addWidget(self._status)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.setObjectName("Ghost")
        cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel.clicked.connect(self.reject)
        ok = QPushButton("Add selected")
        ok.setObjectName("Primary")
        ok.setCursor(Qt.CursorShape.PointingHandCursor)
        ok.clicked.connect(self._accept)
        btn_row.addWidget(cancel)
        btn_row.addWidget(ok)
        lay.addLayout(btn_row)

        QTimer.singleShot(0, self._load)

    # ---- loading --------------------------------------------------------- #
    def _load(self):
        seen: dict = {}   # name → path

        # 1. Running processes (most immediately useful)
        try:
            import psutil
            for proc in psutil.process_iter(["name", "exe"]):
                try:
                    nm  = proc.info["name"] or ""
                    exe = proc.info["exe"]  or ""
                    if nm and exe and nm not in seen:
                        seen[nm] = exe
                except Exception:
                    pass
        except ImportError:
            pass

        # 2. Installed programs from Windows registry
        try:
            import winreg
            _KEYS = [
                (winreg.HKEY_LOCAL_MACHINE,
                 r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
                (winreg.HKEY_LOCAL_MACHINE,
                 r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
                (winreg.HKEY_CURRENT_USER,
                 r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
            ]
            for hive, subkey in _KEYS:
                try:
                    with winreg.OpenKey(hive, subkey) as root:
                        n_sub = winreg.QueryInfoKey(root)[0]
                        for i in range(n_sub):
                            try:
                                sub = winreg.EnumKey(root, i)
                                with winreg.OpenKey(root, sub) as k:
                                    try:
                                        icon_val = winreg.QueryValueEx(k, "DisplayIcon")[0]
                                        # "C:\path\to\app.exe,0"  or just a path
                                        raw = icon_val.split(",")[0].strip().strip('"')
                                        if raw.lower().endswith(".exe") and os.path.isfile(raw):
                                            nm = os.path.basename(raw)
                                            if nm not in seen:
                                                seen[nm] = raw
                                    except Exception:
                                        pass
                            except Exception:
                                pass
                except Exception:
                    pass
        except ImportError:
            pass

        self._all_items = sorted(seen.items(), key=lambda x: x[0].lower())
        self._populate(self._all_items)
        self._status.setText(f"{len(self._all_items)} programs found.  Double-click or press Add.")

    def _populate(self, items):
        self._list.clear()
        for nm, path in items:
            item = QListWidgetItem(f"{nm}   —   {path}")
            item.setData(Qt.ItemDataRole.UserRole, (nm, path))
            self._list.addItem(item)

    def _filter(self, text):
        text = text.lower()
        self._populate([(n, p) for n, p in self._all_items
                        if text in n.lower() or text in p.lower()])

    def _accept(self):
        item = self._list.currentItem()
        if item:
            self._selected = item.data(Qt.ItemDataRole.UserRole)
            self.accept()

    def selected_program(self):
        """Returns (name, path) tuple or None."""
        return self._selected


# ===========================================================================
#  TERMINATOR  (Phase 2 + Phase 2.5)
# ===========================================================================
class TerminatorPage(Page):
    def __init__(self, config, app):
        super().__init__(
            "Terminator",
            "Auto-close one or more programs on a timer. Press the shortcut to arm it.",
            pretty_combo(config.get("hotkeys", "terminator", default="ctrl+alt+1")),
        )
        self.config = config
        self.app    = app
        self.engine = app.terminator

        # ── premium clock widgets ────────────────────────────────────────── #
        clock_sec, clock_v = section()
        clocks_row = QHBoxLayout()
        clocks_row.setSpacing(24)
        clocks_row.addStretch(1)

        clock_col = QVBoxLayout()
        clock_col.setSpacing(4)
        clock_col.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.analog_clock = AnalogClock()
        clock_lbl = muted("Current time")
        clock_lbl.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        clock_col.addWidget(self.analog_clock, 0, Qt.AlignmentFlag.AlignHCenter)
        clock_col.addWidget(clock_lbl)

        ring_col = QVBoxLayout()
        ring_col.setSpacing(4)
        ring_col.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.countdown_ring = CountdownRing()
        ring_lbl = muted("Countdown")
        ring_lbl.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        ring_col.addWidget(self.countdown_ring, 0, Qt.AlignmentFlag.AlignHCenter)
        ring_col.addWidget(ring_lbl)

        clocks_row.addLayout(clock_col)
        clocks_row.addLayout(ring_col)
        clocks_row.addStretch(1)
        clock_v.addLayout(clocks_row)
        self.add(clock_sec)

        # ── status + arm button ──────────────────────────────────────────── #
        fs, vs = section()
        srow = QHBoxLayout()
        self.status_lbl = QLabel()
        self.status_lbl.setObjectName("Body")
        srow.addWidget(self.status_lbl)
        srow.addStretch(1)
        self.arm_btn = QPushButton("Arm")
        self.arm_btn.setObjectName("Primary")
        self.arm_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.arm_btn.clicked.connect(self.engine.toggle)
        srow.addWidget(self.arm_btn)
        vs.addLayout(srow)
        self.add(fs)

        # ── targets ─────────────────────────────────────────────────────── #
        ft, vt = section("Targets")
        vt.addWidget(muted("Add programs to auto-close. Browse for an .exe or pick from your installed apps."))
        self.targets_box = QVBoxLayout()
        self.targets_box.setSpacing(6)
        vt.addLayout(self.targets_box)

        btn_row = QHBoxLayout()
        browse_btn = QPushButton("Browse .exe…")
        browse_btn.setObjectName("Ghost")
        browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_btn.clicked.connect(self._browse)
        pick_btn = QPushButton("Pick program…")
        pick_btn.setObjectName("Ghost")
        pick_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        pick_btn.clicked.connect(self._pick_program)
        btn_row.addWidget(browse_btn)
        btn_row.addWidget(pick_btn)
        btn_row.addStretch(1)
        vt.addLayout(btn_row)
        self.add(ft)

        # ── timer ───────────────────────────────────────────────────────── #
        fm, vm = section("Timer")

        # friendly name for this timer
        nrow = QHBoxLayout()
        nrow.addWidget(body("Name"))
        nrow.addStretch(1)
        self.label_edit = QLineEdit()
        self.label_edit.setPlaceholderText("e.g. Bedtime shutdown")
        self.label_edit.setText(config.get("terminator", "label", default=""))
        self.label_edit.setMaximumWidth(240)
        self.label_edit.textChanged.connect(
            lambda t: config.set(t, "terminator", "label"))
        nrow.addWidget(self.label_edit)
        vm.addLayout(nrow)

        # mode
        mrow = QHBoxLayout()
        mrow.addWidget(body("Mode"))
        mrow.addStretch(1)
        self.mode = QComboBox()
        self.mode.addItems(["Countdown timer", "Clock time"])
        self.mode.setCurrentIndex(
            0 if config.get("terminator", "mode", default="countdown") == "countdown" else 1)
        self.mode.currentIndexChanged.connect(self._mode_changed)
        mrow.addWidget(self.mode)
        vm.addLayout(mrow)

        secs = int(config.get("terminator", "countdown_seconds", default=2700))

        # countdown duration picker (HH : MM : SS)
        self.cd_widget = QWidget()
        cdv = QVBoxLayout(self.cd_widget)
        cdv.setContentsMargins(0, 0, 0, 0)
        cdv.setSpacing(8)
        cdv.addWidget(body("Countdown duration"))
        self.cd_picker = FlipTimePicker("duration")
        self.cd_picker.set_seconds(secs)
        self.cd_picker.changed.connect(self._save_countdown)
        cdv.addWidget(self.cd_picker, 0, Qt.AlignmentFlag.AlignHCenter)
        vm.addWidget(self.cd_widget)

        # clock-time picker (HH : MM : AM/PM)
        self.clock_widget = QWidget()
        clv = QVBoxLayout(self.clock_widget)
        clv.setContentsMargins(0, 0, 0, 0)
        clv.setSpacing(8)
        clv.addWidget(body("Close at this time"))
        self.clock_picker = FlipTimePicker("clock")
        self.clock_picker.set_hhmm(config.get("terminator", "clock_time", default="23:00"))
        self.clock_picker.changed.connect(self._save_clock_picker)
        clv.addWidget(self.clock_picker, 0, Qt.AlignmentFlag.AlignHCenter)
        vm.addWidget(self.clock_widget)

        wrow = QVBoxLayout()
        wrow.addWidget(body("Soft-close wait, then force-close (MM : SS)"))
        self.wait_picker = FlipTimePicker("ms")
        self.wait_picker.set_seconds(int(config.get("terminator", "soft_close_wait", default=90)))
        self.wait_picker.changed.connect(
            lambda: config.set(self.wait_picker.seconds(),
                               "terminator", "soft_close_wait"))
        wrow.addWidget(self.wait_picker, 0, Qt.AlignmentFlag.AlignHCenter)
        vm.addLayout(wrow)

        # after-action
        arow = QHBoxLayout()
        arow.addWidget(body("After targets close"))
        arow.addStretch(1)
        self.after_combo = QComboBox()
        cur_aa = config.get("terminator", "after_action", default="none")
        for key, label in AFTER_ACTIONS:
            self.after_combo.addItem(label, key)
        self.after_combo.setCurrentIndex(
            max(0, [k for k, _ in AFTER_ACTIONS].index(cur_aa)
                if cur_aa in [k for k, _ in AFTER_ACTIONS] else 0))
        self.after_combo.currentIndexChanged.connect(self._save_after_action)
        arow.addWidget(self.after_combo)
        vm.addLayout(arow)

        self.add(fm)
        self.finish()

        # signals
        self.engine.armed_changed.connect(lambda a: self._set_status(a, self.engine.remaining()))
        self.engine.tick.connect(self._on_tick)

        self._mode_changed(self.mode.currentIndex())
        self._refresh_targets()
        self._set_status(self.engine.armed, self.engine.remaining())

    # ---- palette --------------------------------------------------------- #
    def apply_palette(self, p):
        self.analog_clock.apply_palette(p)
        self.countdown_ring.apply_palette(p)
        self.cd_picker.apply_palette(p)
        self.clock_picker.apply_palette(p)
        self.wait_picker.apply_palette(p)

    # ---- tick ------------------------------------------------------------ #
    def _on_tick(self, remaining: int):
        self._set_status(True, remaining)
        total = int(self.config.get("terminator", "countdown_seconds", default=2700))
        self.countdown_ring.set_time(total, remaining, armed=True)

    # ---- status ---------------------------------------------------------- #
    def _set_status(self, armed, rem):
        from .terminator import fmt_duration
        if armed:
            self.status_lbl.setText(f"●  Armed  –  fires in {fmt_duration(rem)}")
            self.status_lbl.setStyleSheet(
                "color:#B08D57; font-weight:600; background:transparent;")
            self.arm_btn.setText("Disarm")
        else:
            self.status_lbl.setText("○  Not armed")
            self.status_lbl.setStyleSheet("color:#8A857B; background:transparent;")
            self.arm_btn.setText("Arm")
            self.countdown_ring.set_time(1, 0, armed=False)

    # ---- targets --------------------------------------------------------- #
    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select a program", "", "Programs (*.exe);;All files (*.*)")
        if path:
            self._add_target_path(path)

    def _pick_program(self):
        dlg = ProgramPickerDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            result = dlg.selected_program()
            if result:
                name, path = result
                self._add_target_path(path, name)

    def _add_target_path(self, path: str, name: str = None):
        targets = list(self.config.get("terminator", "targets", default=[]))
        if any(os.path.normcase(t.get("path", "")) == os.path.normcase(path)
               for t in targets):
            return
        if name is None:
            name = os.path.basename(path)
        targets.append({"name": name, "path": path})
        self.config.set(targets, "terminator", "targets")
        self._refresh_targets()

    def _remove_target(self, index):
        targets = list(self.config.get("terminator", "targets", default=[]))
        if 0 <= index < len(targets):
            targets.pop(index)
            self.config.set(targets, "terminator", "targets")
            self._refresh_targets()

    def _refresh_targets(self):
        while self.targets_box.count():
            item = self.targets_box.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        targets = self.config.get("terminator", "targets", default=[])
        if not targets:
            self.targets_box.addWidget(muted("No targets yet."))
            return
        for i, t in enumerate(targets):
            row = QFrame(); row.setObjectName("Row")
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0); h.setSpacing(10)
            col = QVBoxLayout(); col.setSpacing(0)
            nm  = QLabel(t.get("name", "?")); nm.setObjectName("Body")
            pth = QLabel(t.get("path", "")); pth.setObjectName("Muted")
            pth.setMaximumWidth(420)
            col.addWidget(nm); col.addWidget(pth)
            h.addLayout(col, 1)
            rm = QPushButton("Remove"); rm.setObjectName("Ghost")
            rm.setCursor(Qt.CursorShape.PointingHandCursor)
            rm.clicked.connect(lambda _=False, idx=i: self._remove_target(idx))
            h.addWidget(rm, 0, Qt.AlignmentFlag.AlignVCenter)
            self.targets_box.addWidget(row)

    def _mode_changed(self, idx):
        self.config.set("countdown" if idx == 0 else "clock", "terminator", "mode")
        self.cd_widget.setVisible(idx == 0)
        self.clock_widget.setVisible(idx == 1)

    def _save_countdown(self):
        self.config.set(self.cd_picker.seconds(), "terminator", "countdown_seconds")

    def _save_clock_picker(self):
        self.config.set(self.clock_picker.hhmm(), "terminator", "clock_time")

    def _save_after_action(self, idx):
        key = self.after_combo.itemData(idx)
        # Show a destructive-action warning the first time the user picks one.
        WARNINGS = {
            "shutdown": ("Shut down the computer",
                         "When the Terminator finishes its force-close phase, "
                         "Automator will shut your computer down 5 seconds later. "
                         "Anything unsaved in other programs will be lost."),
            "restart":  ("Restart the computer",
                         "When the Terminator finishes, your PC will restart "
                         "5 seconds later. Save your work first."),
            "sleep":    ("Sleep / hibernate",
                         "When the Terminator finishes, your PC will sleep "
                         "5 seconds later. Anything actively downloading will pause."),
            "logoff":   ("Log off the current user",
                         "When the Terminator finishes, you'll be logged out "
                         "5 seconds later. Save your work first."),
        }
        if key in WARNINGS:
            title, msg = WARNINGS[key]
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Warning)
            box.setWindowTitle(f"Confirm: {title}")
            box.setText(f"⚠  {title}")
            box.setInformativeText(msg + "\n\nKeep this after-action?")
            box.setStandardButtons(
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
            box.setDefaultButton(QMessageBox.StandardButton.Cancel)
            if box.exec() != QMessageBox.StandardButton.Yes:
                # Revert the dropdown to the previously-saved value.
                cur = self.config.get("terminator", "after_action", default="none")
                keys = [k for k, _ in AFTER_ACTIONS]
                cur_idx = keys.index(cur) if cur in keys else 0
                self.after_combo.blockSignals(True)
                self.after_combo.setCurrentIndex(cur_idx)
                self.after_combo.blockSignals(False)
                return
        self.config.set(key, "terminator", "after_action")

    def on_show(self):
        self._refresh_targets()
        self._set_status(self.engine.armed, self.engine.remaining())


# ===========================================================================
#  Other feature pages
# ===========================================================================
class LoopPage(Page):
    def __init__(self, config, app):
        super().__init__(
            "Go With Loop",
            "Automate any program — Chrome by default. Open the target window, "
            "place your cursor over it, then press Start (or the shortcut).",
            pretty_combo(config.get("hotkeys", "loop", default="ctrl+alt+2")),
        )
        self.config = config
        self.app = app
        self.engine = app.loop_engine

        # ── target programs (1+ — engine rotates between them) ──────────── #
        ft, vt = section("Target programs")

        # OPTIONAL multi-target rotation — clickable whole-row toggle.
        self.multi_switch = ToggleSwitch()
        self.multi_switch.setChecked(bool(
            config.get("loop", "multi_target_enabled", default=False)))
        self.multi_switch.toggled.connect(self._on_multi_toggled)
        self._multi_row = _ToggleRow("Run multiple targets (rotate through the list)",
                                     self.multi_switch)
        vt.addWidget(self._multi_row)

        vt.addWidget(muted(
            "When <b>off</b>, the loop drives only target <b>#1</b>. When <b>on</b>, "
            "the engine rotates between every live target, staying on each for its "
            "own <b>Stay</b> seconds.<br>"
            "Targets whose window isn't open are skipped. Scrolls bypass focus "
            "(PostMessage); tab actions (Ctrl+Tab/T/W) bring the target forward first."))
        self.targets_box = QVBoxLayout(); self.targets_box.setSpacing(6)
        self._target_pickers: list = []   # per-row stay pickers (palette tint)
        vt.addLayout(self.targets_box)

        trow = QHBoxLayout()
        add_btn = QPushButton("Add target…"); add_btn.setObjectName("Ghost")
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self._add_target)
        reset_btn = QPushButton("Reset to Chrome only"); reset_btn.setObjectName("Ghost")
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.clicked.connect(self._reset_targets)
        trow.addWidget(add_btn); trow.addWidget(reset_btn); trow.addStretch(1)
        vt.addLayout(trow)
        vt.addWidget(muted(
            "💡 Pro-tip — set Chrome's New Tab to your favourite URL so the "
            "loop's Open-tab action lands there."))
        self.add(ft)
        self._refresh_targets()

        # ── status + start / stop ───────────────────────────────────────── #
        fs, vs = section()
        srow = QHBoxLayout()
        self.status_lbl = QLabel()
        self.status_lbl.setObjectName("Body")
        srow.addWidget(self.status_lbl)
        srow.addStretch(1)
        self.start_btn = QPushButton("Start")
        self.start_btn.setObjectName("Primary")
        self.start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_btn.clicked.connect(self.engine.toggle)
        srow.addWidget(self.start_btn)
        vs.addLayout(srow)
        self.add(fs)

        # ── actions — TOGGLE-ROW (whole row click toggles) + COMPACT PICKER #
        f, v = section("Actions  –  each runs on its own timer")
        intervals = config.get("loop", "intervals", default={})
        enabled = config.get("loop", "actions_enabled", default={})
        self.interval_spins  = {}
        self.action_switches = {}
        for key, label in LOOP_ACTIONS:
            sw = ToggleSwitch()
            sw.setChecked(bool(enabled.get(key, True)))
            sw.toggled.connect(lambda on, k=key: self._save_enabled(k, on))
            picker = CompactFlipSpin(1, 999, int(intervals.get(key, 5)),
                                     suffix=" s")
            picker.valueChanged.connect(lambda val, k=key: self._save_interval(k, val))
            row = _ToggleRow(label, sw, picker)
            v.addWidget(row)
            self.interval_spins[key] = picker
            self.action_switches[key] = sw
        v.addWidget(muted(
            "Click anywhere on a row to flip its toggle. Its interval stays saved "
            "either way. Keep the intervals different so two actions never fire on "
            "the same tick."))
        self.add(f)

        # ── tuning ──────────────────────────────────────────────────────── #
        f2, v2 = section("Tuning")
        self._mode_keys = ["manual", "randomizer", "humanizer"]
        mrow = QHBoxLayout()
        mrow.addWidget(body("Mode"))
        mrow.addStretch(1)
        self.mode = QComboBox()
        self.mode.addItems(["Manual", "Randomizer", "Humanizer (uses learned rhythm)"])
        cur_mode = config.get("loop", "mode", default="manual")
        self.mode.setCurrentIndex(
            self._mode_keys.index(cur_mode) if cur_mode in self._mode_keys else 0)
        self.mode.currentIndexChanged.connect(self._save_mode)
        mrow.addWidget(self.mode)
        v2.addLayout(mrow)

        srow2 = QHBoxLayout()
        srow2.addWidget(body("Scroll amount"))
        srow2.addStretch(1)
        self.scroll_spin = QSpinBox()
        self.scroll_spin.setRange(100, 2000); self.scroll_spin.setSingleStep(100)
        self.scroll_spin.setSuffix(" px")
        self.scroll_spin.setValue(int(config.get("loop", "scroll_amount", default=400)))
        self.scroll_spin.valueChanged.connect(
            lambda val: config.set(val, "loop", "scroll_amount"))
        srow2.addWidget(self.scroll_spin)
        v2.addLayout(srow2)

        trow2 = QHBoxLayout()
        trow2.addWidget(body("Keep at least"))
        trow2.addStretch(1)
        self.min_tabs_spin = QSpinBox()
        self.min_tabs_spin.setRange(1, 50); self.min_tabs_spin.setSuffix(" tabs")
        self.min_tabs_spin.setValue(int(config.get("loop", "min_tabs", default=4)))
        self.min_tabs_spin.valueChanged.connect(
            lambda val: config.set(val, "loop", "min_tabs"))
        trow2.addWidget(self.min_tabs_spin)
        v2.addLayout(trow2)

        v2.addWidget(muted(
            "Randomizer jitters timing so it looks less robotic. Humanizer replays your "
            "learned rhythm (run <b>Learning</b> first to fill it in) with a soft ±20% "
            "jitter. The loop only closes tabs it opened itself — it never closes your "
            "own tabs. Place your cursor over the target — the loop does NOT move your "
            "cursor for you."))
        self.add(f2)
        self.finish()

        self.engine.running_changed.connect(self._set_running)
        self._set_running(self.engine.running)

    # ---- targets (list) ------------------------------------------------- #
    def _refresh_targets(self):
        while self.targets_box.count():
            item = self.targets_box.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self._target_pickers = []
        targets = self.config.get("loop", "targets", default=[]) or []
        if not targets:
            self.targets_box.addWidget(muted("No targets yet — add at least one."))
            return
        for i, t in enumerate(targets):
            row = QFrame(); row.setObjectName("Row")
            h = QHBoxLayout(row); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(10)

            # priority badge
            order = QLabel(f"#{i+1}"); order.setObjectName("Muted")
            order.setFixedWidth(28)
            h.addWidget(order, 0, Qt.AlignmentFlag.AlignVCenter)

            col = QVBoxLayout(); col.setSpacing(0)
            nm = QLabel(t.get("name", "?")); nm.setObjectName("Body")
            ex = QLabel(t.get("exe", "")); ex.setObjectName("Muted")
            col.addWidget(nm); col.addWidget(ex)
            h.addLayout(col, 1)

            # per-target stay picker (how long this target keeps focus)
            stay_lbl = QLabel("Stay"); stay_lbl.setObjectName("Muted")
            h.addWidget(stay_lbl, 0, Qt.AlignmentFlag.AlignVCenter)
            stay_picker = CompactFlipSpin(
                1, 9999, int(t.get("stay_secs", 30)), suffix=" s",
                width=96, height=30)
            stay_picker.valueChanged.connect(
                lambda v, idx=i: self._save_stay(idx, v))
            h.addWidget(stay_picker, 0, Qt.AlignmentFlag.AlignVCenter)
            self._target_pickers.append(stay_picker)

            rm = QPushButton("Remove"); rm.setObjectName("Ghost")
            rm.setCursor(Qt.CursorShape.PointingHandCursor)
            rm.clicked.connect(lambda _=False, idx=i: self._remove_target(idx))
            h.addWidget(rm, 0, Qt.AlignmentFlag.AlignVCenter)
            self.targets_box.addWidget(row)

    def _save_stay(self, index: int, secs: int):
        targets = list(self.config.get("loop", "targets", default=[]) or [])
        if 0 <= index < len(targets):
            targets[index] = {**targets[index], "stay_secs": int(secs)}
            self.config.set(targets, "loop", "targets")

    def _add_target(self):
        dlg = ProgramPickerDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            sel = dlg.selected_program()
            if not sel:
                return
            name, path = sel
            exe = os.path.basename(path).lower()
            targets = list(self.config.get("loop", "targets", default=[]) or [])
            # de-dupe by exe (case-insensitive)
            if any(t.get("exe", "").lower() == exe for t in targets):
                return
            targets.append({"name": name, "exe": exe, "class": "",
                            "stay_secs": 30})
            self.config.set(targets, "loop", "targets")
            self._refresh_targets()

    def _remove_target(self, index: int):
        targets = list(self.config.get("loop", "targets", default=[]) or [])
        if 0 <= index < len(targets):
            targets.pop(index)
            self.config.set(targets, "loop", "targets")
            self._refresh_targets()

    def _reset_targets(self):
        self.config.set(
            [{"name": "Google Chrome", "exe": "chrome.exe",
              "class": "Chrome_WidgetWin_1", "stay_secs": 30}],
            "loop", "targets")
        self._refresh_targets()

    def _on_multi_toggled(self, on: bool):
        self.config.set(bool(on), "loop", "multi_target_enabled")
        # Refresh status text so it reflects the new mode.
        self._set_running(self.engine.running)

    # ---- per-action ----------------------------------------------------- #
    def _save_enabled(self, key, on):
        self.config.set(bool(on), "loop", "actions_enabled", key)

    def _save_interval(self, key, val):
        self.config.set(val, "loop", "intervals", key)

    def _save_mode(self, idx):
        self.config.set(self._mode_keys[idx], "loop", "mode")

    def _set_running(self, running):
        self.start_btn.setText("Stop" if running else "Start")
        if running:
            targets = self.config.get("loop", "targets", default=[]) or []
            multi = bool(self.config.get("loop", "multi_target_enabled", default=False))
            if multi and len(targets) > 1:
                self.status_lbl.setText(
                    f"●  Running — rotating across {len(targets)} targets")
            elif targets:
                self.status_lbl.setText(
                    f"●  Running — driving {targets[0].get('name', 'target')}")
            else:
                self.status_lbl.setText("●  Running")
            self.status_lbl.setStyleSheet(
                "color:#B08D57; font-weight:600; background:transparent;")
        else:
            self.status_lbl.setText("○  Idle")
            self.status_lbl.setStyleSheet("color:#8A857B; background:transparent;")

    def apply_palette(self, p):
        for sw in self.action_switches.values():
            sw.set_colors(p["accent"], p["switch_off"], "#FFFFFF")
        for picker in self.interval_spins.values():
            picker.set_chevron_color(p.get("icon", "#888"))
        for picker in self._target_pickers:
            picker.set_chevron_color(p.get("icon", "#888"))
        self.multi_switch.set_colors(p["accent"], p["switch_off"], "#FFFFFF")


class LearningPage(Page):
    def __init__(self, config, app):
        start = pretty_combo(config.get("hotkeys", "learning_start", default="ctrl+alt+plus"))
        stop  = pretty_combo(config.get("hotkeys", "learning_stop",  default="ctrl+alt+-"))
        super().__init__(
            "Learning",
            "Records your real browsing rhythm so Humanizer mode can copy it. "
            "Press Start, then browse normally — wheel scrolls and Ctrl+Tab / "
            "Ctrl+T / Ctrl+W are watched system-wide.")
        self.config = config
        self.app = app
        self.engine = app.learning_engine

        # ── status + start/stop ─────────────────────────────────────────── #
        fs, vs = section("Controls")
        srow = QHBoxLayout()
        self.status_lbl = QLabel(); self.status_lbl.setObjectName("Body")
        srow.addWidget(self.status_lbl, 1)
        self.toggle_btn = QPushButton("Start learning")
        self.toggle_btn.setObjectName("Primary")
        self.toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_btn.clicked.connect(self.engine.toggle)
        srow.addWidget(self.toggle_btn)
        vs.addLayout(srow)

        srow2 = QHBoxLayout()
        srow2.addWidget(body("Shortcuts:"))
        srow2.addWidget(kbd(start)); srow2.addWidget(QLabel("Start"))
        srow2.addSpacing(12)
        srow2.addWidget(kbd(stop));  srow2.addWidget(QLabel("Stop"))
        srow2.addStretch(1)
        vs.addLayout(srow2)
        self.add(fs)

        # ── live counts (updated every 1s while recording) ──────────────── #
        fc, vc = section("Live counts (this session)")
        grid = QGridLayout(); grid.setHorizontalSpacing(18); grid.setVerticalSpacing(8)
        self._live_labels = {}
        for i, (key, lbl) in enumerate([
            ("scrolls",    "Wheel scrolls"),
            ("tab_switch", "Tab switches (Ctrl+Tab)"),
            ("tab_open",   "Tabs opened (Ctrl+T)"),
            ("tab_close",  "Tabs closed (Ctrl+W)"),
            ("app_switch", "App switches (foreground change)"),
        ]):
            grid.addWidget(body(lbl), i, 0)
            v = QLabel("0"); v.setObjectName("Muted")
            grid.addWidget(v, i, 1, alignment=Qt.AlignmentFlag.AlignRight)
            self._live_labels[key] = v
        vc.addLayout(grid)
        self.add(fc)

        # ── how it works / privacy ───────────────────────────────────────── #
        fi, vi = section("What it learns & privacy")
        vi.addWidget(body(
            "&bull; Time between scrolls and how far you scroll.<br>"
            "&bull; How often you switch tabs (Ctrl+Tab).<br>"
            "&bull; How long you keep a tab open before closing it (Ctrl+W).<br><br>"
            "Recording is <b>only</b> mouse-wheel and the three Ctrl shortcuts — "
            "no keystroke text is captured. Data stays on your computer "
            "(%APPDATA%\\Automator). Switch the Loop to <b>Humanizer</b> mode to "
            "play back the average of what was learned."))
        self.add(fi)
        self.finish()

        # signals
        self.engine.state.connect(self._on_state_changed)
        self._on_state_changed(self.engine.recording)

        # live-update timer (1s) — pulls counts straight from the engine
        self._tick = QTimer(self)
        self._tick.setInterval(1000)
        self._tick.timeout.connect(self._refresh_live)
        self._tick.start()

    def _on_state_changed(self, recording: bool):
        if recording:
            self.toggle_btn.setText("Stop learning")
            self.status_lbl.setText("●  Recording — browse normally")
            self.status_lbl.setStyleSheet(
                "color:#B08D57; font-weight:600; background:transparent;")
        else:
            self.toggle_btn.setText("Start learning")
            self.status_lbl.setText("○  Stopped")
            self.status_lbl.setStyleSheet("color:#8A857B; background:transparent;")
            self._refresh_live()

    def _refresh_live(self):
        counts = self.engine.live_counts() if self.engine.recording else {
            k: 0 for k in self._live_labels}
        for k, lbl in self._live_labels.items():
            lbl.setText(str(counts.get(k, 0)))


class YourDataPage(Page):
    def __init__(self, config):
        super().__init__(
            "Your Data",
            "A live view of what the app has learned. "
            "Opening this pauses the target program first.",
            pretty_combo(config.get("hotkeys", "your_data", default="ctrl+alt+3")))
        self.config = config
        f, v = section("Learned averages")
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(18); self.grid.setVerticalSpacing(10)
        v.addLayout(self.grid)
        self.add(f)
        self._labels = {}
        rows = [
            ("samples",                  "Samples recorded",                ""),
            ("avg_scroll_interval",      "Avg. time between scrolls",       "s"),
            ("avg_scroll_amount",        "Avg. scroll amount",              "px"),
            ("avg_tab_switch_interval",  "Avg. time between tab switches",  "s"),
            ("avg_app_switch_interval",  "Avg. time between app switches",  "s"),
            ("avg_time_before_close",    "Avg. time before closing a tab",  "s"),
        ]
        for i, (key, label, unit) in enumerate(rows):
            self.grid.addWidget(body(label), i, 0)
            val = QLabel("-"); val.setObjectName("Muted")
            self.grid.addWidget(val, i, 1, alignment=Qt.AlignmentFlag.AlignRight)
            self._labels[key] = (val, unit)
        self.finish()

    def on_show(self):
        for key, (lbl, unit) in self._labels.items():
            v = self.config.get("learning", key, default=0)
            if isinstance(v, float):
                v = round(v, 2)
            lbl.setText(f"{v}{(' ' + unit) if unit else ''}")


# ===========================================================================
#  Footer pages: Terms, About, More info → (Manual, Founder)
# ===========================================================================
class TermsPage(Page):
    def __init__(self):
        super().__init__("Terms and conditions",
                         "Last updated: June 2026.  Please read carefully.")
        items = [
            ("1. Acceptance",
             "By installing or using this application (the \"Software\"), you agree to these Terms. "
             "If you do not agree, do not install or use the Software."),
            ("2. What the Software does",
             "Automator is a Windows utility that automates actions on your own computer when triggered "
             "by keyboard shortcuts: closing programs on a timer (Terminator), scrolling and managing "
             "tabs in any target application (Go With Loop), and recording / replaying your rhythm "
             "(Learning / Humanizer). It runs silently in the background via the system tray. "
             "Additional features include system-level after-actions (shutdown, restart, sleep, "
             "log off), customisable notifications, an installed-program picker, a Windows-style "
             "flip time picker, a hotkey recorder, and a built-in offline Helper bot that answers "
             "questions about the app from a local knowledge base."),
            ("3. Licence",
             "You are granted a personal, non-exclusive, non-transferable licence to use the Software "
             "on computers you own or control. You may not resell, sublicense, or redistribute the "
             "Software without written permission from the author."),
            ("4. Acceptable use",
             "You agree to use the Software only on systems and programs you are authorised to control, "
             "and in compliance with all applicable laws and the terms of any third-party software or "
             "website you interact with (including Google Chrome). You are solely responsible for how "
             "you use the automation features."),
            ("5. Your responsibility & data loss",
             "The Terminator feature can force-close programs, which MAY CAUSE UNSAVED WORK TO BE LOST. "
             "The after-action options (shutdown, restart, sleep, log off) will immediately act on your "
             "entire system when the Terminator cycle completes. You choose the targets, timers, and "
             "after-action; you are responsible for the consequences. Always save your work before "
             "arming the Terminator. Built-in safeguards skip critical system processes and anything "
             "in your protected list, but no safeguard is guaranteed."),
            ("6. No warranty",
             "The Software is provided \"AS IS\" without warranty of any kind, express or implied, "
             "including merchantability, fitness for a particular purpose, and non-infringement. "
             "The author does not warrant that the Software will be error-free or uninterrupted."),
            ("7. Limitation of liability",
             "To the maximum extent permitted by law, the author shall not be liable for any indirect, "
             "incidental, special, consequential, or punitive damages, or any loss of data, profits, or "
             "business, arising from your use of (or inability to use) the Software."),
            ("8. Privacy & data",
             "The Software runs entirely on your computer. Your settings and learned data are stored "
             "locally in %APPDATA%\\Automator. The Software does not collect, transmit, or sell your "
             "personal data. Any future online features will be opt-in and described separately."),
            ("9. Third-party software",
             "Browser automation targets Google Chrome, owned by its respective rightsholders. "
             "This Software is not affiliated with, endorsed by, or sponsored by Google."),
            ("10. Updates & changes",
             "The Software may offer updates from time to time. These Terms may be revised; continued "
             "use after a change constitutes acceptance of the revised Terms."),
            ("11. Termination",
             "You may stop using and uninstall the Software at any time. This licence terminates "
             "automatically if you breach these Terms."),
            ("12. Contact",
             "Questions about these Terms? Contact the author: <b>@editor</b>."),
        ]
        for title, txt in items:
            f, v = section(title)
            v.addWidget(body(txt))
            self.add(f)
        self.finish()


class AboutPage(Page):
    """Merged page: app overview + details + features + founder + helper link.
    (The old separate 'More info' page was rolled into this one.)"""

    def __init__(self, app):
        super().__init__("About", "")
        self.app = app

        # ── overview ─────────────────────────────────────────────────────── #
        f, v = section()
        v.addWidget(body(
            f"<span style='font-size:18px;'><b>{APP_NAME}</b></span><br>"
            "Background automation utility for Windows."))
        v.addWidget(body(
            "Automator sits in your system tray and responds instantly to keyboard "
            "shortcuts – no window needed. It closes programs on a timer, automates "
            "Chrome (or any app) browsing, learns your rhythm, and can shut down or "
            "restart your PC when done."))
        self.add(f)

        # ── helper bot card ─────────────────────────────────────────────── #
        helper = OptionCard("chat", "Ask the Helper",
                            "Need help? Ask the in-app Helper anything about Automator "
                            "— shortcuts, features, settings, troubleshooting.")
        helper.clicked.connect(lambda: app.go_to("ai"))
        self.add(helper)

        # ── details ─────────────────────────────────────────────────────── #
        f2, v2 = section("Details")
        grid = QGridLayout()
        grid.setHorizontalSpacing(18); grid.setVerticalSpacing(8)
        details = [
            ("Version",      "0.5.3  (multi-target toggle + Inno installer)"),
            ("Platform",     "Windows 10 / 11"),
            ("Built with",   "Python + PyQt6"),
            ("Data storage", "Local only (%APPDATA%\\Automator)"),
            ("Author",       "@editor"),
            ("Copyright",    "© 2026 @editor. All rights reserved."),
        ]
        for i, (k, val) in enumerate(details):
            lab = QLabel(k); lab.setObjectName("Muted")
            grid.addWidget(lab, i, 0)
            grid.addWidget(body(val), i, 1)
        v2.addLayout(grid)
        self.add(f2)

        # ── features ────────────────────────────────────────────────────── #
        f3, v3 = section("Features")
        v3.addWidget(body(
            "&bull; <b>Terminator</b> – auto-close programs on a countdown or clock timer.<br>"
            "&bull; <b>Flip time picker</b> – Windows-style HH:MM:SS / HH:MM AM/PM, "
            "chevrons OR typing.<br>"
            "&bull; <b>After-action</b> – shutdown / restart / sleep / log off when done.<br>"
            "&bull; <b>Go With Loop</b> – automate ANY app (Chrome by default) with "
            "per-action enable + intervals + randomizer mode.<br>"
            "&bull; <b>Helper (AI)</b> – ask anything about Automator in a chat window.<br>"
            "&bull; <b>Learning + Humanizer</b> – mimic your real browsing rhythm (Phase 4).<br>"
            "&bull; <b>Notifications</b> – fully customisable title, body, per-category.<br>"
            "&bull; <b>Liquid-glass UI</b> – premium analog clock, countdown ring, glass panels.<br>"
            "&bull; <b>Hotkey recorder</b> – click and press 3+ keys, no typing required.<br>"
            "&bull; <b>Accordion settings</b> – collapse what you don't need.<br>"
            "&bull; <b>Program picker</b> – choose targets from running/installed apps.<br>"
            "&bull; <b>Multi-monitor</b>, <b>snap</b> + <b>maximise</b> (keeps taskbar)."))
        self.add(f3)

        # ── founder section (was its own page) — pulls from author.py ────── #
        f4, v4 = section("About the founder")
        row = QHBoxLayout()
        self._avatar = QLabel(); self._avatar.setFixedSize(56, 56)
        self._avatar_name = AUTHOR.get("avatar", "user")
        self._avatar.setPixmap(svg_pixmap(self._avatar_name, CARD_ICON, 56, 1.6))
        row.addWidget(self._avatar, 0, Qt.AlignmentFlag.AlignTop)
        col = QVBoxLayout(); col.setSpacing(2)
        nm = QLabel(AUTHOR.get("name", "@editor"))
        nm.setObjectName("SectionTitle")
        col.addWidget(nm)
        col.addWidget(muted(AUTHOR.get("title", "Founder & Developer")))
        row.addLayout(col, 1)
        v4.addLayout(row)
        v4.addWidget(body(AUTHOR.get("bio", "")))

        # Quick links (contact / website)
        meta = []
        if AUTHOR.get("contact"):
            meta.append(f"&bull; Contact: <b>{AUTHOR['contact']}</b>")
        if AUTHOR.get("website"):
            meta.append(f"&bull; Website: <b>{AUTHOR['website']}</b>")
        if meta:
            v4.addWidget(body("<br>".join(meta)))

        # Social icon row — each social entry becomes a clickable round icon.
        self._social_btns: list = []   # list of (button, icon_name, url)
        social_row = QHBoxLayout()
        social_row.setSpacing(8)
        social_row.setContentsMargins(0, 6, 0, 0)
        any_social = False
        for label, icon_name, url in AUTHOR.get("social", []):
            if not url:
                continue
            any_social = True
            b = QPushButton(); b.setObjectName("Social")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFixedSize(44, 44); b.setIconSize(QSize(20, 20))
            b.setToolTip(f"{label} — {url}")
            b.clicked.connect(lambda _checked=False, u=url: _open_url(u))
            social_row.addWidget(b)
            self._social_btns.append((b, icon_name, url))
        if any_social:
            social_row.addStretch(1)
            v4.addLayout(social_row)
        self.add(f4)
        self.finish()
        self._helper_card = helper

    def apply_palette(self, p):
        self._helper_card.icon.setPixmap(svg_pixmap("chat", p["accent"], 26))
        self._helper_card.chev.setPixmap(svg_pixmap("chevron", p["accent"], 18))
        self._avatar.setPixmap(svg_pixmap(self._avatar_name, p["accent"], 56, 1.6))
        for b, name, _ in self._social_btns:
            b.setIcon(svg_icon(name, p["text"], 20, 1.8))


def _open_url(url: str):
    """Open a URL (http/https/mailto) in the user's default handler."""
    try:
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl(url))
    except Exception:
        # Fallback to webbrowser
        try:
            import webbrowser
            webbrowser.open(url)
        except Exception:
            pass


# ===========================================================================
#  HELPER (AI) — pseudo-AI chat trained on a hand-written knowledge base
# ===========================================================================
class AIHelperPage(QWidget):
    """Chat-style helper page (not inherited from Page so we can pin the input
    bar at the bottom).  Layout:

        [ Header: title + subtitle                ]
        [ Suggestions chips (hidden after 1st msg) ]
        [ Scrollable thread (autoscrolls to bottom)]
        [ Sticky input bar                         ]
    """

    def __init__(self, config, app):
        super().__init__()
        self.setObjectName("Page")
        self.config = config
        self.app = app
        self._first_sent = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── header (sticky at top) ──────────────────────────────────────── #
        head = QWidget()
        hv = QVBoxLayout(head)
        hv.setContentsMargins(26, 22, 26, 8); hv.setSpacing(6)
        title = QLabel("Helper (AI)"); title.setObjectName("PageTitle")
        sub = QLabel(
            "Ask me anything about Automator — shortcuts, features, settings, "
            "troubleshooting.")
        sub.setObjectName("PageSubtitle"); sub.setWordWrap(True)
        hv.addWidget(title); hv.addWidget(sub)
        root.addWidget(head)

        # ── scrollable thread (chips + bubbles live here) ───────────────── #
        scroll = QScrollArea()
        scroll.setObjectName("ChatScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll = scroll
        thread_inner = QWidget()
        thread_inner.setObjectName("Page")
        tv = QVBoxLayout(thread_inner)
        tv.setContentsMargins(26, 8, 26, 16); tv.setSpacing(10)
        self.thread_v = tv

        # quick-question chips (a single frame we can show/hide on first send)
        chips_frame = QFrame(); chips_frame.setObjectName("Section")
        chips_frame.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        cv = QVBoxLayout(chips_frame); cv.setContentsMargins(18, 16, 18, 16)
        title_chip = QLabel("Try a question"); title_chip.setObjectName("SectionTitle")
        cv.addWidget(title_chip)
        grid = QGridLayout(); grid.setHorizontalSpacing(8); grid.setVerticalSpacing(8)
        for i, q in enumerate(HELPER_SUGGESTIONS):
            chip = QPushButton(q); chip.setObjectName("ChatChip")
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.clicked.connect(lambda _=False, t=q: self._ask(t))
            grid.addWidget(chip, i // 2, i % 2)
        cv.addLayout(grid)
        self._chips_frame = chips_frame
        tv.addWidget(chips_frame)

        tv.addStretch(1)        # keeps bubbles top-aligned until they fill
        scroll.setWidget(thread_inner)
        root.addWidget(scroll, 1)

        # ── input bar (sticky at the bottom — DOES NOT scroll) ──────────── #
        input_bar = QFrame(); input_bar.setObjectName("ChatInputBar")
        input_bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        ib = QHBoxLayout(input_bar)
        ib.setContentsMargins(26, 12, 26, 14); ib.setSpacing(10)
        self.input = QLineEdit()
        self.input.setPlaceholderText("Ask the Helper a question…")
        self.input.returnPressed.connect(self._send)
        send = QPushButton("Send"); send.setObjectName("Primary")
        send.setCursor(Qt.CursorShape.PointingHandCursor)
        send.clicked.connect(self._send)
        ib.addWidget(self.input, 1); ib.addWidget(send)
        root.addWidget(input_bar)

        self._greet()

    def on_show(self):
        # focus the input on every visit
        QTimer.singleShot(0, self.input.setFocus)

    def _greet(self):
        self._bubble(
            "Hi! 👋 I'm the <b>Automator Helper</b>. I can answer questions "
            "about every feature in this app. Tap a suggestion below, or type "
            "your own question.",
            user=False)

    def _bubble(self, text: str, user: bool):
        wrap = QFrame()
        wrap.setObjectName("ChatBubbleUser" if user else "ChatBubble")
        wrap.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        wv = QVBoxLayout(wrap); wv.setContentsMargins(0, 0, 0, 0)
        lbl = QLabel(text); lbl.setWordWrap(True)
        lbl.setTextFormat(Qt.TextFormat.RichText)
        lbl.setStyleSheet("background: transparent;")
        wv.addWidget(lbl)
        row = QHBoxLayout()
        if user:
            row.addStretch(1); row.addWidget(wrap, 4)
        else:
            row.addWidget(wrap, 4); row.addStretch(1)
        # Insert BEFORE the stretch (last item), so messages stack downwards
        # under the chips / earlier bubbles.
        self.thread_v.insertLayout(self.thread_v.count() - 1, row)
        # Auto-scroll to bottom after the layout settles
        QTimer.singleShot(0, self._scroll_to_bottom)

    def _scroll_to_bottom(self):
        bar = self._scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _send(self):
        q = self.input.text().strip()
        if not q:
            return
        self.input.clear()
        self._ask(q)

    def _ask(self, question: str):
        # Hide suggestion chips after the user sends (or taps) the FIRST message.
        if not self._first_sent:
            self._first_sent = True
            self._chips_frame.setVisible(False)
        self._bubble(question, user=True)
        answer = helper_answer(question, self.config)
        QTimer.singleShot(140, lambda: self._bubble(answer, user=False))


# --------------------------------------------------------------------------- #
#  Helper knowledge base + matcher (rule-based, no model)                     #
# --------------------------------------------------------------------------- #
HELPER_SUGGESTIONS = [
    "Hi!",
    "How do I use the Terminator?",
    "How do I start the Loop?",
    "Can I automate apps other than Chrome?",
    "How do I record a hotkey?",
    "What's the shortcut to stop everything?",
    "How do I change the theme?",
    "Where is my data stored?",
]

# Conversational filler — short, friendly replies for greetings & small-talk.
HELPER_GREETINGS = [
    {
        "tags": ["hello", "hi", "hey", "howdy", "greetings", "yo",
                 "good morning", "good afternoon", "good evening", "hii", "hiii"],
        "answer": (
            "Hi there! 👋 I'm the <b>Automator Helper</b>. "
            "Ask me anything about how this app works — Terminator, Go With Loop, "
            "hotkeys, the picker, settings, troubleshooting. Tap a suggestion or "
            "type your question."),
    },
    {
        "tags": ["thanks", "thank you", "thx", "ty", "appreciate", "cheers",
                 "thank u", "much appreciated"],
        "answer": "You're welcome! 🙂 Happy to help. Anything else?",
    },
    {
        "tags": ["bye", "goodbye", "see you", "see ya", "cya", "later",
                 "good night", "gn", "talk later"],
        "answer": ("Take care! 👋 Press <b>Ctrl+Alt+`</b> any time to bring "
                   "the dashboard back."),
    },
    {
        "tags": ["who are you", "what are you", "your name", "yourself",
                 "introduce yourself", "about you"],
        "answer": (
            "I'm the <b>Automator Helper</b> — a small offline bot built into "
            "Automator. I read your question, match it against my knowledge "
            "base of every feature, and reply. I don't go online and I don't "
            "store anything you ask. Edit my answers in "
            "<code>flow_app/pages.py</code> → <code>HELPER_KB</code>."),
    },
    {
        "tags": ["how are you", "are you good", "how's it going", "you doing"],
        "answer": "Doing great, thanks for asking! 😄 What would you like to know?",
    },
    {
        "tags": ["help", "i need help", "can you help", "please help"],
        "answer": (
            "Of course! What part of Automator? Pick one: "
            "<b>Terminator</b>, <b>Go With Loop</b>, <b>shortcuts</b>, "
            "<b>settings</b>, <b>notifications</b>, <b>picker</b>, "
            "or <b>data storage</b>. Or just type your question in plain English."),
    },
    {
        "tags": ["sorry", "my bad", "oops"],
        "answer": "No worries at all. 🙂 What can I help with?",
    },
]


HELPER_KB = [
    {
        "tags": ["terminator", "arm", "auto-close", "close program", "kill program",
                 "shutdown program", "timer", "countdown"],
        "answer": (
            "<b>Terminator</b> auto-closes programs on a timer.<br>"
            "1. Open the <b>Terminator</b> page from the sidebar.<br>"
            "2. Add one or more <b>targets</b> – click <i>Browse .exe</i> or "
            "<i>Pick program</i> (shows your installed + running apps).<br>"
            "3. Pick a mode (<b>Countdown</b> HH:MM:SS or <b>Clock time</b> HH:MM AM/PM) "
            "and set the time with the flip picker.<br>"
            "4. Click <b>Arm</b> – or press <b>Ctrl+Alt+1</b>.<br><br>"
            "When the time fires, it sends a polite close, waits your soft-close grace, "
            "then force-closes anything still running. Optionally shut down / restart / "
            "sleep / log off after."),
    },
    {
        "tags": ["loop", "go with loop", "chrome", "scroll", "tabs", "automate browser",
                 "automation"],
        "answer": (
            "<b>Go With Loop</b> automates a target app (Chrome by default).<br>"
            "1. Open the target window.<br>"
            "2. <b>Place your cursor over it</b> (the loop does NOT move your cursor).<br>"
            "3. On the Go With Loop page, click <b>Start</b> — or press <b>Ctrl+Alt+2</b>.<br><br>"
            "Each action (scroll up/down/left/right, change/open/close tab) runs on "
            "its own timer with a unique interval. Untick any action you don't want. "
            "The loop only closes tabs it opened itself — it never closes your own."),
    },
    {
        "tags": ["stop", "halt", "kill", "cancel", "stop all", "emergency stop",
                 "loop won't stop", "loop not stopping", "doesn't stop"],
        "answer": (
            "<b>Stopping things.</b><br>"
            "&bull; <b>Loop:</b> press its hotkey (<b>Ctrl+Alt+2</b>) again, or click "
            "<b>Stop</b> on the Loop page.<br>"
            "&bull; <b>Terminator:</b> press <b>Ctrl+Alt+1</b> again to disarm.<br>"
            "&bull; <b>Everything at once:</b> press <b>Ctrl+Alt+0</b> (Stop all "
            "actions). This disarms the Terminator and stops the Loop instantly.<br><br>"
            "If the Loop's hotkey feels unresponsive while it's spamming Ctrl+T/W/Tab, "
            "use <b>Ctrl+Alt+0</b> — it's the most reliable kill switch."),
    },
    {
        "tags": ["any app", "other app", "not chrome", "different app", "target",
                 "pick target", "change target", "another browser", "firefox", "edge"],
        "answer": (
            "Yes — the Loop drives <b>any single program</b>, not just Chrome.<br>"
            "On the Go With Loop page, click <b>Change…</b> next to the target — "
            "the program picker shows everything running + installed. Pick one and "
            "the Loop will drive that.<br><br>"
            "Click <b>Reset to Chrome</b> any time to switch back. Tab actions "
            "(Ctrl+Tab / Ctrl+T / Ctrl+W) assume a browser; for other apps, the "
            "scroll actions still work but those key combos may do nothing."),
    },
    {
        "tags": ["hotkey", "shortcut", "remap", "rebind", "record", "set hotkey",
                 "change shortcut", "key combo"],
        "answer": (
            "<b>Recording a hotkey:</b><br>"
            "1. Open <b>Settings</b> → <b>Shortcut keys</b>.<br>"
            "2. Click the box next to the action you want to rebind.<br>"
            "3. Press your modifier(s) then the main key, one by one "
            "(<b>minimum 3 keys</b>, ending with a non-modifier).<br>"
            "4. The combo saves automatically. Press <b>Esc</b> to cancel.<br><br>"
            "Example: press <b>Ctrl</b> → <b>Alt</b> → <b>1</b> → it commits as "
            "<i>Ctrl + Alt + 1</i>."),
    },
    {
        "tags": ["theme", "dark mode", "light mode", "system theme", "appearance"],
        "answer": (
            "Open <b>Settings</b> → <b>Appearance</b> → choose <b>Light</b>, <b>Dark</b>, "
            "or <b>System (follow Windows)</b>. The change applies immediately. "
            "System mode tracks <i>Settings → Personalization → Colors → "
            "Choose your default app mode</i>."),
    },
    {
        "tags": ["data", "storage", "where saved", "config", "settings file",
                 "appdata", "json", "privacy"],
        "answer": (
            "Everything is local. Settings and learned data live in "
            "<b>%APPDATA%\\Automator\\config.json</b>. Nothing is sent over the "
            "internet — Automator is fully offline."),
    },
    {
        "tags": ["tray", "system tray", "background", "minimize to tray",
                 "close to tray", "quit"],
        "answer": (
            "Closing the window keeps Automator running in the <b>system tray</b> by "
            "default. Right-click the tray icon for <b>Show / Stop all / Quit</b>. "
            "Press <b>Ctrl+Alt+`</b> any time to bring the dashboard back.<br><br>"
            "You can flip both behaviours in <b>Settings → Startup &amp; tray</b> "
            "(close button quits vs. minimises; minimise button minimises vs. hides)."),
    },
    {
        "tags": ["notification", "toast", "title", "message", "duration"],
        "answer": (
            "Settings → <b>Notifications</b> lets you enable/disable per category "
            "(Terminator, Loop, Learning), set a duration, and override the title "
            "and body text with anything you like. Leave the override fields blank "
            "for the default text."),
    },
    {
        "tags": ["picker", "flip picker", "time picker", "type number", "alarm picker"],
        "answer": (
            "The big flip picker (HH:MM:SS or HH:MM:AM/PM) is fully editable.<br>"
            "&bull; Click the up/down chevrons.<br>"
            "&bull; Scroll the mouse wheel over a column.<br>"
            "&bull; Click a column and <b>type a number directly</b> — press Tab to "
            "confirm.<br>"
            "For AM/PM, type <b>A</b> or <b>P</b>."),
    },
    {
        "tags": ["after action", "shutdown", "restart", "sleep", "logoff", "log off",
                 "auto shutdown"],
        "answer": (
            "On the Terminator page, set <b>After targets close</b> to: <i>Nothing</i>, "
            "<b>Shut down</b>, <b>Restart</b>, <b>Sleep / hibernate</b>, or "
            "<b>Log off</b>. It runs the chosen system action 5 seconds after the "
            "force-close phase ends. Save your work first — it's a real shutdown."),
    },
    {
        "tags": ["learning", "humanizer", "rhythm", "record browsing"],
        "answer": (
            "<b>Learning</b> records your real browsing rhythm (Phase 4 — coming next): "
            "time between scrolls, scroll distance, tab-switch interval, time before "
            "closing a tab. Then switch the Loop to <b>Humanizer</b> mode and it "
            "replays the average of what it learned, so the automation feels human. "
            "See live numbers on <b>Your Data</b>."),
    },
    {
        "tags": ["homepage", "new tab", "url", "start page", "pro tip"],
        "answer": (
            "💡 <b>Pro-tip</b> — set Chrome's New Tab to your favourite URL. "
            "In Chrome: <i>Settings → On startup → Open a specific page or set of "
            "pages</i>, or use a New-Tab extension. The Loop's <b>Open-tab</b> action "
            "will then land on that URL every time."),
    },
    {
        "tags": ["maximize", "maximise", "fullscreen", "snap", "size", "resize"],
        "answer": (
            "Click the maximise button (or double-click the title bar) to fill the "
            "screen — the taskbar stays visible. Drag the title bar to a screen edge "
            "for Windows snap, or hover the maximise button for Win11 snap layouts. "
            "Resize from any edge or corner."),
    },
]


import re as _re

_PUNCT_RE = _re.compile(r"[^\w\s']+")


def _tokenize(text: str) -> set:
    """Lowercase, strip punctuation, return the set of words in `text`."""
    clean = _PUNCT_RE.sub(" ", text.lower())
    return {w for w in clean.split() if w}


def helper_answer(question: str, _config) -> str:
    """Broader keyword matcher: phrase-match on multi-word tags, word-level
    match on single-word tags.  Greetings/small-talk come first because they're
    cheap to detect and feel friendlier.  Pure keyword matching, offline, no
    model, no network."""
    q = (question or "").lower().strip()
    if not q:
        return _HELPER_DEFAULT
    q_words = _tokenize(q)

    def _score(entries):
        best, best_score = None, 0
        for entry in entries:
            score = 0
            for tag in entry["tags"]:
                tag = tag.lower()
                if " " in tag:
                    if tag in q:
                        score += 4     # multi-word phrase = strong signal
                else:
                    if tag in q_words:
                        score += 2     # whole-word match
                    elif tag in q:
                        score += 1     # substring fallback
            if score > best_score:
                best, best_score = entry, score
        return best, best_score

    # 1. Greetings / small-talk first — they almost always have whole-word hits.
    g, gs = _score(HELPER_GREETINGS)
    # 2. Real KB.
    k, ks = _score(HELPER_KB)
    # Greetings only win if they actually scored AND the KB didn't.
    if g and (gs >= ks and gs > 0):
        return g["answer"]
    if k:
        return k["answer"]
    return _HELPER_DEFAULT


_HELPER_DEFAULT = (
    "I'm not totally sure on that one — could you rephrase? "
    "I'm best at questions about the <b>Terminator</b>, <b>Go With Loop</b>, "
    "<b>hotkeys</b>, <b>settings</b>, <b>notifications</b>, the "
    "<b>flip picker</b>, the <b>maximise</b> button, or where your "
    "<b>data</b> is stored. You can also tap a suggestion above.")


# ===========================================================================
#  SETTINGS  (Phase 3 – accordion + hotkey recorder)
# ===========================================================================
class SettingsPage(Page):
    def __init__(self, config, app):
        super().__init__("Settings",
                         "Customise appearance, startup, notifications, safety and shortcuts. "
                         "Tap a section to expand it.")
        self.config    = config
        self.app       = app
        self._switches = []   # ToggleSwitch instances for recolor
        self._collapsibles: list = []

        def _wrap(title):
            cs = CollapsibleSection(title, expanded=False)
            self._collapsibles.append(cs)
            return cs, cs.body_layout

        # ── Appearance ─────────────────────────────────────────────────── #
        fa, va = _wrap("Appearance")
        cur_theme = config.get("theme", default="system")
        self._theme_combo = self._dropdown_row(
            va, "Theme", "Choose light, dark, or follow Windows.",
            ["Light", "Dark", "System (follow Windows)"],
            {"light": 0, "dark": 1, "system": 2}.get(cur_theme, 2),
            self._on_theme)
        self.add(fa)

        # ── Startup & tray ─────────────────────────────────────────────── #
        fb, vb = _wrap("Startup & tray")
        b = config.get("behavior", default={})

        self._startup_combo = self._dropdown_row(
            vb, "Launch at Windows startup",
            "Start automatically when you log in.",
            ["Disabled", "Enabled"],
            1 if b.get("launch_at_startup", False) else 0,
            lambda i: self._on_startup(i == 1))

        self._startmin_combo = self._dropdown_row(
            vb, "On launch",
            "Show the dashboard, or start quietly in the tray.",
            ["Show the dashboard", "Start minimised to tray"],
            1 if b.get("start_minimized", False) else 0,
            lambda i: config.set(i == 1, "behavior", "start_minimized"))

        self._close_combo = self._dropdown_row(
            vb, "Close button (×)",
            "Quit the app, or keep it running in the tray.",
            ["Quit the app", "Minimise to tray (keep running)"],
            1 if b.get("close_to_tray", True) else 0,
            lambda i: config.set(i == 1, "behavior", "close_to_tray"))

        self._min_combo = self._dropdown_row(
            vb, "Minimise button",
            "Normal minimise, or hide to the tray.",
            ["Normal minimise", "Minimise to tray"],
            1 if b.get("minimize_to_tray", True) else 0,
            lambda i: config.set(i == 1, "behavior", "minimize_to_tray"))
        self.add(fb)

        # ── Notifications ──────────────────────────────────────────────── #
        fn, vn = _wrap("Notifications")
        ncfg = config.get("notifications", default={})

        self._notif_combo = self._dropdown_row(
            vn, "Notifications",
            "Master switch for all toast notifications.",
            ["Enabled", "Disabled"],
            0 if ncfg.get("enabled", True) else 1,
            lambda i: config.set(i == 0, "notifications", "enabled"))

        self._notif_term = self._dropdown_row(
            vn, "Terminator events", "",
            ["Show", "Hide"],
            0 if ncfg.get("terminator", True) else 1,
            lambda i: config.set(i == 0, "notifications", "terminator"))

        self._notif_loop = self._dropdown_row(
            vn, "Loop events", "",
            ["Show", "Hide"],
            0 if ncfg.get("loop", True) else 1,
            lambda i: config.set(i == 0, "notifications", "loop"))

        self._notif_learn = self._dropdown_row(
            vn, "Learning events", "",
            ["Show", "Hide"],
            0 if ncfg.get("learning", True) else 1,
            lambda i: config.set(i == 0, "notifications", "learning"))

        dur_row = QHBoxLayout()
        dur_row.addWidget(body("Duration"))
        dur_row.addStretch(1)
        self._dur_spin = QSpinBox()
        self._dur_spin.setRange(500, 30000)
        self._dur_spin.setSingleStep(500)
        self._dur_spin.setSuffix(" ms")
        self._dur_spin.setValue(int(ncfg.get("duration_ms", 3000)))
        self._dur_spin.valueChanged.connect(
            lambda v: config.set(v, "notifications", "duration_ms"))
        dur_row.addWidget(self._dur_spin)
        vn.addLayout(dur_row)

        vn.addWidget(muted("Leave the fields below blank to use the default notification text."))

        title_row = QHBoxLayout()
        title_row.addWidget(body("Custom title")); title_row.addStretch(1)
        self._custom_title = QLineEdit(ncfg.get("custom_title", ""))
        self._custom_title.setPlaceholderText("Default (e.g. \"Terminator\")")
        self._custom_title.setMinimumWidth(200)
        self._custom_title.editingFinished.connect(
            lambda: config.set(self._custom_title.text().strip(),
                               "notifications", "custom_title"))
        title_row.addWidget(self._custom_title)
        vn.addLayout(title_row)

        msg_row = QHBoxLayout()
        msg_row.addWidget(body("Custom message")); msg_row.addStretch(1)
        self._custom_msg = QLineEdit(ncfg.get("custom_message", ""))
        self._custom_msg.setPlaceholderText("Default message text")
        self._custom_msg.setMinimumWidth(200)
        self._custom_msg.editingFinished.connect(
            lambda: config.set(self._custom_msg.text().strip(),
                               "notifications", "custom_message"))
        msg_row.addWidget(self._custom_msg)
        vn.addLayout(msg_row)
        self.add(fn)

        # ── Terminator safety ──────────────────────────────────────────── #
        fc, vc = _wrap("Terminator safety")

        self._warn_combo = self._dropdown_row(
            vc, "Warn before force-closing",
            "Show a notification shortly before a target is killed.",
            ["Yes – show warning", "No warning"],
            0 if b.get("warn_before_kill", True) else 1,
            lambda i: config.set(i == 0, "behavior", "warn_before_kill"))

        wcol = QVBoxLayout()
        wcol.addWidget(body("Warning lead time (MM : SS)"))
        self._warn_picker = FlipTimePicker("ms")
        self._warn_picker.set_seconds(int(b.get("warn_seconds", 60)))
        self._warn_picker.changed.connect(
            lambda: config.set(self._warn_picker.seconds(), "behavior", "warn_seconds"))
        wcol.addWidget(self._warn_picker, 0, Qt.AlignmentFlag.AlignHCenter)
        vc.addLayout(wcol)

        vc.addWidget(muted("Critical Windows processes are always protected automatically."))

        prot_title = QLabel("Protected programs (never force-closed)")
        prot_title.setObjectName("Body")
        vc.addWidget(prot_title)
        self.prot_box = QVBoxLayout(); self.prot_box.setSpacing(6)
        vc.addLayout(self.prot_box)

        addrow = QHBoxLayout()
        self.prot_edit = QLineEdit()
        self.prot_edit.setPlaceholderText("e.g. code.exe")
        addrow.addWidget(self.prot_edit, 1)
        addbtn = QPushButton("Add"); addbtn.setObjectName("Ghost")
        addbtn.setCursor(Qt.CursorShape.PointingHandCursor)
        addbtn.clicked.connect(self._add_protected)
        addrow.addWidget(addbtn)
        vc.addLayout(addrow)
        self.add(fc)

        # ── Shortcuts (click → press 3+ keys) ───────────────────────────── #
        f4, v4 = _wrap("Shortcut keys")
        v4.addWidget(muted(
            "Click a box, then press your keys one by one — minimum 3, "
            "ending with a non-modifier. Esc cancels. No two shortcuts may match."))
        self._hk_recorders = {}
        hotkeys = config.get("hotkeys", default={})
        for action, label in HK_LABELS.items():
            row = QHBoxLayout()
            nm = QLabel(label); nm.setObjectName("Body"); nm.setFixedWidth(168)
            rec = HotkeyRecorder(hotkeys.get(action, ""))
            rec.captured.connect(lambda combo, a=action: self._on_capture(a, combo))
            row.addWidget(nm); row.addWidget(rec, 1)
            v4.addLayout(row)
            self._hk_recorders[action] = rec
        self._hk_status = QLabel(""); self._hk_status.setObjectName("Muted")
        v4.addWidget(self._hk_status)
        self.add(f4)
        self.finish()

        self._refresh_protected()

    # ---- dropdown row helper --------------------------------------------- #
    def _dropdown_row(self, parent_v, label, desc, options, current_idx, on_change):
        row_w = QFrame(); row_w.setObjectName("Row")
        h = QHBoxLayout(row_w)
        h.setContentsMargins(0, 4, 0, 4); h.setSpacing(12)
        texts = QVBoxLayout(); texts.setSpacing(1)
        l = QLabel(label); l.setObjectName("Body")
        texts.addWidget(l)
        if desc:
            texts.addWidget(muted(desc))
        h.addLayout(texts, 1)
        combo = QComboBox()
        combo.addItems(options)
        combo.setCurrentIndex(current_idx)
        combo.setMinimumWidth(190)
        combo.setCursor(Qt.CursorShape.PointingHandCursor)
        combo.currentIndexChanged.connect(on_change)
        h.addWidget(combo, 0, Qt.AlignmentFlag.AlignVCenter)
        parent_v.addWidget(row_w)
        return combo

    # ---- theme ----------------------------------------------------------- #
    def _on_theme(self, idx):
        mapping = {0: "light", 1: "dark", 2: "system"}
        self.app.apply_theme(mapping.get(idx, "system"))

    # ---- startup --------------------------------------------------------- #
    def _on_startup(self, enabled):
        self.config.set(enabled, "behavior", "launch_at_startup")
        set_launch_at_startup(enabled)

    # ---- protected ------------------------------------------------------- #
    def _add_protected(self):
        name = self.prot_edit.text().strip()
        if not name:
            return
        lst = list(self.config.get("terminator", "protected", default=[]))
        if name.lower() not in [x.lower() for x in lst]:
            lst.append(name)
            self.config.set(lst, "terminator", "protected")
        self.prot_edit.clear()
        self._refresh_protected()

    def _remove_protected(self, name):
        lst = [x for x in self.config.get("terminator", "protected", default=[])
               if x.lower() != name.lower()]
        self.config.set(lst, "terminator", "protected")
        self._refresh_protected()

    def _refresh_protected(self):
        while self.prot_box.count():
            item = self.prot_box.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        lst = self.config.get("terminator", "protected", default=[])
        if not lst:
            self.prot_box.addWidget(muted("None added yet.")); return
        for name in lst:
            row = QFrame(); row.setObjectName("Row")
            h = QHBoxLayout(row); h.setContentsMargins(0, 0, 0, 0)
            lbl = QLabel(name); lbl.setObjectName("Body")
            h.addWidget(lbl, 1)
            rm = QPushButton("Remove"); rm.setObjectName("Ghost")
            rm.setCursor(Qt.CursorShape.PointingHandCursor)
            rm.clicked.connect(lambda _=False, n=name: self._remove_protected(n))
            h.addWidget(rm)
            self.prot_box.addWidget(row)

    # ---- shortcuts (per-recorder save + live conflict check) ------------ #
    def _on_capture(self, action: str, combo: str):
        # Conflict check across ALL currently-set hotkeys (live state, not config).
        norm = combo.lower().replace(" ", "")
        for other_action, rec in self._hk_recorders.items():
            if other_action == action:
                continue
            other = rec.text().lower().replace(" ", "")
            if other and other == norm:
                # Refuse the new combo, restore previous saved value.
                self._hk_status.setText(
                    f"⚠ Conflict: that combo is already used by "
                    f"{HK_LABELS[other_action]}. Not saved.")
                old = self.config.get("hotkeys", action, default="")
                self._hk_recorders[action].set_combo(old)
                return
        self.config.set(combo, "hotkeys", action)
        ok = self.app.reload_hotkeys()
        self._hk_status.setText(
            f"Saved: {HK_LABELS[action]} → {pretty_combo(combo)}"
            if ok else "Saved (hotkey engine unavailable).")

    def apply_palette(self, p):
        for sw in self._switches:
            sw.set_colors(p["accent"], p["switch_off"], "#FFFFFF")
        for cs in self._collapsibles:
            cs.set_chevron_color(p.get("icon", "#888"))
