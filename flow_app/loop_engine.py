"""
Go With Loop engine — drives Google Chrome with timed scroll / tab actions.

Pure Win32 (ctypes SendInput) so it works offline with no third-party input
library, and is safe on Python 3.14 (the `keyboard` lib crashes there).

Design:
- Each action runs on its OWN single-shot QTimer that reschedules itself, so the
  configured intervals stay distinct and actions never fire on the same tick.
- Scrolling moves the cursor over the Chrome window and sends a real mouse wheel
  (wheel events go to the window under the cursor, not the focused one).
- Tab actions send Ctrl+Tab / Ctrl+T / Ctrl+W to the foreground (Chrome).
- The loop never closes tabs it did not open (so it can't close the user's own
  tabs / go below the starting tab count). `min_tabs` is a best-effort floor.
"""

import sys

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

ACTIONS = ["scroll_down", "scroll_up", "scroll_left", "scroll_right",
           "change_tab", "open_tab", "close_tab"]

# --------------------------------------------------------------------------- #
#  Win32 input plumbing                                                        #
# --------------------------------------------------------------------------- #
_WIN = sys.platform == "win32"

if _WIN:
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32

    VK_CONTROL = 0x11
    VK_MENU    = 0x12   # ALT
    VK_TAB     = 0x09
    KEYEVENTF_KEYUP    = 0x0002
    INPUT_MOUSE        = 0
    INPUT_KEYBOARD     = 1
    MOUSEEVENTF_WHEEL  = 0x0800
    MOUSEEVENTF_HWHEEL = 0x1000
    WHEEL_DELTA        = 120
    SW_RESTORE         = 9
    SW_SHOW            = 5
    WM_MOUSEWHEEL      = 0x020A
    WM_MOUSEHWHEEL     = 0x020E

    ULONG_PTR = wintypes.WPARAM

    class _KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
                    ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                    ("dwExtraInfo", ULONG_PTR)]

    class _MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG),
                    ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]

    class _INPUTUNION(ctypes.Union):
        _fields_ = [("ki", _KEYBDINPUT), ("mi", _MOUSEINPUT)]

    class _INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]

    def _send(*inputs):
        n = len(inputs)
        arr = (_INPUT * n)(*inputs)
        user32.SendInput(n, arr, ctypes.sizeof(_INPUT))

    def _key(vk, up=False):
        return _INPUT(type=INPUT_KEYBOARD,
                      u=_INPUTUNION(ki=_KEYBDINPUT(
                          wVk=vk, wScan=0,
                          dwFlags=(KEYEVENTF_KEYUP if up else 0),
                          time=0, dwExtraInfo=0)))

    def _wheel(delta, horizontal=False):
        return _INPUT(type=INPUT_MOUSE,
                      u=_INPUTUNION(mi=_MOUSEINPUT(
                          dx=0, dy=0, mouseData=delta & 0xFFFFFFFF,
                          dwFlags=(MOUSEEVENTF_HWHEEL if horizontal else MOUSEEVENTF_WHEEL),
                          time=0, dwExtraInfo=0)))

    def send_ctrl_key(vk):
        _send(_key(VK_CONTROL), _key(vk), _key(vk, up=True), _key(VK_CONTROL, up=True))

    def _proc_name(hwnd):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        try:
            import psutil
            return psutil.Process(pid.value).name().lower()
        except Exception:
            return ""

    _ENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def find_target(exe: str = "", wnd_class: str = ""):
        """Return the HWND of a visible top-level window matching the given
        exe name (case-insensitive) and/or window class.  Returns 0 if
        nothing matches.

        SAFETY: if BOTH filters are empty we refuse to match anything — a
        malformed saved target must not silently grab a random window."""
        exe = (exe or "").lower()
        wnd_class = wnd_class or ""
        if not exe and not wnd_class:
            return 0
        found = []

        def _cb(hwnd, _lparam):
            if not user32.IsWindowVisible(hwnd):
                return True
            if wnd_class:
                buf = ctypes.create_unicode_buffer(256)
                user32.GetClassNameW(hwnd, buf, 256)
                if buf.value != wnd_class:
                    return True
            if exe and _proc_name(hwnd) != exe:
                return True
            # require a non-empty title to skip ghost / hidden windows
            tbuf = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(hwnd, tbuf, 256)
            if not tbuf.value.strip():
                return True
            found.append(hwnd)
            return False

        user32.EnumWindows(_ENUMPROC(_cb), 0)
        return found[0] if found else 0

    def focus_window(hwnd):
        """Bring `hwnd` to the foreground.  Uses the classic phantom-ALT trick
        to unlock SetForegroundWindow's protection.  Restores ONLY if the
        window is iconified (so a maximised target stays maximised)."""
        if not hwnd:
            return
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, SW_RESTORE)
        else:
            user32.ShowWindow(hwnd, SW_SHOW)
        # Phantom ALT keypress — undoes Windows' "no foreground switch" lock.
        _send(_key(VK_MENU), _key(VK_MENU, up=True))
        user32.BringWindowToTop(hwnd)
        if not user32.SetForegroundWindow(hwnd):
            # AttachThreadInput fallback for stubborn focus changes.
            fg = user32.GetForegroundWindow()
            if fg and fg != hwnd:
                fg_thread     = user32.GetWindowThreadProcessId(fg,   None)
                target_thread = user32.GetWindowThreadProcessId(hwnd, None)
                if fg_thread and target_thread and fg_thread != target_thread:
                    user32.AttachThreadInput(fg_thread, target_thread, True)
                    user32.SetForegroundWindow(hwnd)
                    user32.BringWindowToTop(hwnd)
                    user32.AttachThreadInput(fg_thread, target_thread, False)

    def is_window(hwnd):
        return bool(user32.IsWindow(hwnd))

    def scroll(hwnd, amount, horizontal=False):
        """Send wheel events DIRECTLY to `hwnd` via PostMessage — bypasses the
        focused-window routing that broke after a few scrolls, and doesn't
        touch the user's cursor."""
        if not hwnd:
            return
        rect = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        cx = (rect.left + rect.right) // 2
        cy = (rect.top + rect.bottom) // 2
        notches = max(1, abs(int(amount)) // 100)
        delta = WHEEL_DELTA if amount > 0 else -WHEEL_DELTA
        msg = WM_MOUSEHWHEEL if horizontal else WM_MOUSEWHEEL
        # WM_MOUSEWHEEL: HIWORD(wParam) = signed delta, LOWORD(wParam) = keys
        # lParam: HIWORD = screen-Y, LOWORD = screen-X.  Use signed casts so
        # negative deltas survive the round-trip.
        wparam = ctypes.c_int(delta << 16).value
        lparam = ((cy & 0xFFFF) << 16) | (cx & 0xFFFF)
        for _ in range(notches):
            user32.PostMessageW(hwnd, msg, wparam, lparam)

else:  # non-Windows stubs so the module imports anywhere
    def find_target(exe="", wnd_class=""): return 0
    def focus_window(hwnd):  pass
    def is_window(hwnd):     return False
    def scroll(hwnd, amount, horizontal=False): pass
    def send_ctrl_key(vk):   pass
    VK_TAB = 0x09


# --------------------------------------------------------------------------- #
#  Engine                                                                      #
# --------------------------------------------------------------------------- #
class LoopEngine(QObject):
    message         = pyqtSignal(str)
    running_changed = pyqtSignal(bool)

    def __init__(self, config):
        super().__init__()
        self.config = config
        self.running = False
        # Multi-target state: list of (hwnd, name) tuples + current index.
        self._targets: list = []
        self._cur_idx = 0
        self._opened_per_target: list = []   # tabs WE opened per target
        self._mode = "manual"
        self._rr = 0.4
        self._timers = {}
        for a in ACTIONS:
            t = QTimer(self)
            t.setSingleShot(True)
            t.timeout.connect(lambda a=a: self._on_timer(a))
            self._timers[a] = t
        # Round-robin switch timer (only used when >1 target).
        self._switch_timer = QTimer(self)
        self._switch_timer.timeout.connect(self._rotate_target)

    # ---- multi-target helpers ------------------------------------------- #
    @property
    def _hwnd(self):
        """Current target's HWND (kept as a property so existing callers work)."""
        return self._targets[self._cur_idx][0] if self._targets else 0

    @property
    def _opened(self):
        return self._opened_per_target[self._cur_idx] if self._opened_per_target else 0

    def _inc_opened(self, delta: int):
        if self._opened_per_target:
            i = self._cur_idx
            self._opened_per_target[i] = max(0, self._opened_per_target[i] + delta)

    # ---- lifecycle ------------------------------------------------------- #
    def toggle(self):
        self.stop() if self.running else self.start()

    def start(self):
        if self.running:
            return
        if not _WIN:
            self.message.emit("Go With Loop needs Windows.")
            return
        targets_cfg = self.config.get("loop", "targets", default=[]) or []
        if not targets_cfg:
            self.message.emit("No loop targets set — add at least one program "
                              "on the Loop page.")
            return

        # Multi-target rotation is opt-in.  If it's off, run only the first
        # configured target and never rotate.
        if not bool(self.config.get("loop", "multi_target_enabled", default=False)):
            targets_cfg = targets_cfg[:1]

        # Resolve each configured target → HWND; skip ones that aren't open.
        resolved = []
        missing  = []
        for t in targets_cfg:
            nm  = t.get("name",  "?")
            exe = t.get("exe",   "")
            cls = t.get("class", "")
            stay = int(t.get("stay_secs", 30))
            hwnd = find_target(exe=exe, wnd_class=cls)
            if hwnd:
                resolved.append((hwnd, nm, stay))
            else:
                missing.append(nm)
        if not resolved:
            self.message.emit("None of your loop targets are open. Launch one "
                              "(or more) and try Start again.")
            return

        self._targets = resolved
        self._opened_per_target = [0] * len(resolved)
        self._cur_idx = 0
        self._mode = self.config.get("loop", "mode", default="manual")
        self._rr = float(self.config.get("loop", "randomizer_range", default=0.4))
        focus_window(self._hwnd)
        self.running = True
        for a in ACTIONS:
            self._arm(a)

        # Arm the round-robin only when we have >1 live target.  Each target
        # carries its own stay duration; the rotation timer uses the CURRENT
        # target's stay_secs as its single-shot interval.
        if len(resolved) > 1:
            self._switch_timer.setSingleShot(True)
            stay0 = max(1, resolved[0][2])
            self._switch_timer.start(stay0 * 1000)
        self.running_changed.emit(True)

        names = ", ".join(n for _, n, _ in resolved)
        miss_note = f" (skipped: {', '.join(missing)})" if missing else ""
        if len(resolved) > 1:
            self.message.emit(
                f"Loop running on {len(resolved)} targets — {names}. "
                f"Each target keeps focus for its own stay-time.{miss_note} "
                "Cursor doesn't need to be over the window (scrolls go straight "
                "to the target).")
        else:
            self.message.emit(
                f"Loop running on {names}.{miss_note} "
                "Press the shortcut again (or Stop) to end.")

    def stop(self):
        if not self.running:
            return
        for t in self._timers.values():
            t.stop()
        self._switch_timer.stop()
        self.running = False
        self.running_changed.emit(False)
        self.message.emit("Loop stopped.")

    def _rotate_target(self):
        """Advance to the next live target (skip any whose window has closed).
        Re-arms the switch timer using the NEW target's stay_secs."""
        if not self.running or not self._targets:
            return
        # Filter out dead HWNDs as we go.
        live = [t for t in self._targets if is_window(t[0])]
        if not live:
            self.message.emit("All loop target windows were closed — loop stopped.")
            self.stop()
            return
        if len(live) != len(self._targets):
            self._targets = live
            # truncate / pad per-target counters
            self._opened_per_target = self._opened_per_target[:len(live)] + \
                [0] * max(0, len(live) - len(self._opened_per_target))
            self._cur_idx %= len(self._targets)
        if len(self._targets) > 1:
            self._cur_idx = (self._cur_idx + 1) % len(self._targets)
        hwnd, name, stay = self._targets[self._cur_idx]
        focus_window(hwnd)
        self.message.emit(f"Loop → {name}")
        if len(self._targets) > 1:
            self._switch_timer.start(max(1, int(stay)) * 1000)

    # ---- scheduling ------------------------------------------------------ #
    # Map each loop action to the learning-stat key whose average should
    # drive its interval in humanizer mode.
    _HUMANIZER_MAP = {
        "scroll_up":    "avg_scroll_interval",
        "scroll_down":  "avg_scroll_interval",
        "scroll_left":  "avg_scroll_interval",
        "scroll_right": "avg_scroll_interval",
        "change_tab":   "avg_tab_switch_interval",
        "open_tab":     "avg_tab_switch_interval",
        "close_tab":    "avg_time_before_close",
    }

    def _interval_ms(self, base_secs: int, action: str = "") -> int:
        import random
        base = float(base_secs)
        if self._mode == "humanizer":
            # Use the learned average for this action (if any); fall back to
            # the user's manual interval.  Always add a ±20% organic jitter
            # so we don't fire at perfectly clockwork intervals.
            key = self._HUMANIZER_MAP.get(action)
            learned = float(self.config.get("learning", key, default=0) or 0)
            if learned > 0.2:
                base = learned
            jitter = base * 0.20
            base = max(0.4, base + random.uniform(-jitter, jitter))
        elif self._mode == "randomizer":
            jitter = base * self._rr
            base = max(0.5, base + random.uniform(-jitter, jitter))
        return max(200, int(base * 1000))

    def _arm(self, action: str):
        # Skip actions the user disabled via the per-action toggles.
        enabled = self.config.get("loop", "actions_enabled", default={})
        if not enabled.get(action, True):
            return
        base = int(self.config.get("loop", "intervals", default={}).get(action, 0))
        if base <= 0:
            return
        self._timers[action].start(self._interval_ms(base, action))

    def _on_timer(self, action: str):
        if not self.running:
            return
        # If the current target's window died, try to rotate to a live one.
        if not is_window(self._hwnd):
            self._rotate_target()
        if self.running and is_window(self._hwnd):
            try:
                self._perform(action)
            except Exception as ex:
                self.message.emit(f"Loop action '{action}' failed: {ex}")
        # ALWAYS re-arm while running — otherwise a single missed tick (e.g.
        # while rotating) would silently kill that action forever.
        if self.running:
            self._arm(action)

    # ---- actions --------------------------------------------------------- #
    def _perform(self, action: str):
        # Refocus only for tab/key actions — for scroll we deliberately leave
        # focus alone so the user can keep typing elsewhere if they want.
        amt = int(self.config.get("loop", "scroll_amount", default=400))
        if action == "scroll_down":
            scroll(self._hwnd, -amt)
        elif action == "scroll_up":
            scroll(self._hwnd, +amt)
        elif action == "scroll_left":
            scroll(self._hwnd, -amt, horizontal=True)
        elif action == "scroll_right":
            scroll(self._hwnd, +amt, horizontal=True)
        elif action == "change_tab":
            focus_window(self._hwnd)
            send_ctrl_key(VK_TAB)
        elif action == "open_tab":
            focus_window(self._hwnd)
            send_ctrl_key(ord("T"))
            self._inc_opened(+1)
        elif action == "close_tab":
            # Safe-tabs rule: only close tabs we opened ourselves (never the
            # user's), AND never let the tab count drop below min_tabs.  We
            # don't know the user's exact starting count, so min_tabs acts as
            # a floor on the number of tabs WE'VE opened (per target).
            min_tabs = int(self.config.get("loop", "min_tabs", default=4))
            if self._opened > 0 and self._opened > max(0, min_tabs - 1):
                focus_window(self._hwnd)
                send_ctrl_key(ord("W"))
                self._inc_opened(-1)
