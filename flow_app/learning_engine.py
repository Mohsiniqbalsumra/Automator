"""
Learning engine — records the user's real browsing rhythm so the Humanizer
loop mode can mimic it.  Uses low-level Windows hooks (WH_KEYBOARD_LL +
WH_MOUSE_LL) to capture:

  - Mouse wheel scrolls (intervals + magnitude)
  - Ctrl+Tab        → tab-switch interval
  - Ctrl+W          → time-before-closing-a-tab
  - Ctrl+T          → (not currently averaged — just counted)

Hooks fire synchronously on the thread that installed them (main / GUI),
piggybacking on Qt's message loop.  We keep each callback small (constant
work — append a timestamp) so Windows never disables us for slowness.

NEVER raise from inside the C-called callbacks — always CallNextHookEx and
return.  Idle gaps over MAX_GAP seconds are dropped from averages so going
AFK while learning doesn't wreck your numbers.
"""

import ctypes
import sys
import time

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

# how long a gap can be before we treat it as "user went AFK" and skip it
MAX_GAP_SECS = 60.0

# --------------------------------------------------------------------------- #
_WIN = sys.platform == "win32"

if _WIN:
    from ctypes import wintypes

    user32   = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    LRESULT   = ctypes.c_long
    ULONG_PTR = wintypes.WPARAM
    HOOKPROC  = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int,
                                   wintypes.WPARAM, wintypes.LPARAM)

    user32.SetWindowsHookExW.argtypes = [
        ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
    user32.SetWindowsHookExW.restype  = wintypes.HHOOK
    user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
    user32.CallNextHookEx.argtypes = [
        wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    user32.CallNextHookEx.restype  = LRESULT

    # CRITICAL: GetModuleHandleW returns a 64-bit HMODULE.  Without an explicit
    # restype, ctypes defaults to c_int (32-bit), which TRUNCATES the upper
    # 32 bits and gives SetWindowsHookExW an invalid module handle →
    # Win32 error 126 ("module not found") on every Learning Start.
    kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetModuleHandleW.restype  = wintypes.HMODULE

    user32.GetForegroundWindow.restype = wintypes.HWND

    WH_KEYBOARD_LL = 13
    WH_MOUSE_LL    = 14
    WM_KEYDOWN     = 0x0100
    WM_KEYUP       = 0x0101
    WM_SYSKEYDOWN  = 0x0104
    WM_SYSKEYUP    = 0x0105
    WM_MOUSEWHEEL  = 0x020A

    VK_CONTROL = 0x11
    VK_LCONTROL = 0xA2
    VK_RCONTROL = 0xA3
    VK_TAB     = 0x09
    VK_T       = 0x54
    VK_W       = 0x57

    class _POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

    class _KBDLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [
            ("vkCode",      wintypes.DWORD),
            ("scanCode",    wintypes.DWORD),
            ("flags",       wintypes.DWORD),
            ("time",        wintypes.DWORD),
            ("dwExtraInfo", ULONG_PTR),
        ]

    class _MSLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [
            ("pt",          _POINT),
            ("mouseData",   wintypes.DWORD),
            ("flags",       wintypes.DWORD),
            ("time",        wintypes.DWORD),
            ("dwExtraInfo", ULONG_PTR),
        ]


# --------------------------------------------------------------------------- #
def _avg(items):
    return (sum(items) / len(items)) if items else 0.0


def _intervals(times, max_gap=MAX_GAP_SECS):
    out = []
    for i in range(1, len(times)):
        d = times[i] - times[i-1]
        if 0 < d < max_gap:
            out.append(d)
    return out


class LearningEngine(QObject):
    """Records user input, computes averages, stores them in `config.learning.*`."""

    message  = pyqtSignal(str)      # human-readable status
    state    = pyqtSignal(bool)     # True=recording, False=stopped
    progress = pyqtSignal(dict)     # counts dict (for live UI)

    def __init__(self, config):
        super().__init__()
        self.config = config
        self.recording = False
        self._kb_hook = None
        self._ms_hook = None
        self._kb_proc = None
        self._ms_proc = None
        # Foreground-window poller (no hook needed — cheap polling).
        self._focus_poll = QTimer(self)
        self._focus_poll.setInterval(300)
        self._focus_poll.timeout.connect(self._on_focus_poll)
        self._reset_stats()

    # ---- public --------------------------------------------------------- #
    def toggle(self):
        self.stop() if self.recording else self.start()

    def start(self) -> bool:
        if self.recording:
            return True
        if not _WIN:
            self.message.emit("Learning needs Windows.")
            return False
        self._reset_stats()
        # Keep both proc references alive — losing them GCs the C callback.
        self._kb_proc = HOOKPROC(self._on_kb)
        self._ms_proc = HOOKPROC(self._on_ms)
        h_mod = kernel32.GetModuleHandleW(None)
        self._kb_hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._kb_proc, h_mod, 0)
        self._ms_hook = user32.SetWindowsHookExW(WH_MOUSE_LL,    self._ms_proc, h_mod, 0)
        if not (self._kb_hook and self._ms_hook):
            self._cleanup_hooks()
            err = kernel32.GetLastError()
            self.message.emit(f"Could not install input hooks (Win32 error {err}).")
            return False
        # Start the foreground-window poller so we capture app/tab switches
        # that don't go through Ctrl+Tab (Alt+Tab, taskbar clicks, etc.).
        self._last_focus_hwnd = user32.GetForegroundWindow() or 0
        self._focus_poll.start()
        self.recording = True
        self.state.emit(True)
        self.message.emit("Learning — browse / use your apps normally. "
                          "Press the stop shortcut when done.")
        return True

    def stop(self):
        if not self.recording:
            return
        self._focus_poll.stop()
        self._cleanup_hooks()
        self._save_averages()
        self.recording = False
        self.state.emit(False)
        self.message.emit("Learning stopped. Averages saved to Your Data.")

    def live_counts(self) -> dict:
        return {
            "scrolls":    len(self._scroll_times),
            "tab_switch": len(self._tab_switch_times),
            "tab_open":   len(self._tab_open_times),
            "tab_close":  len(self._tab_close_times),
            "app_switch": len(self._app_switch_times),
        }

    # ---- internals ------------------------------------------------------ #
    def _reset_stats(self):
        self._scroll_times: list  = []
        self._scroll_deltas: list = []
        self._tab_switch_times: list = []
        self._tab_open_times: list   = []
        self._tab_close_times: list  = []
        self._app_switch_times: list = []
        self._last_focus_hwnd = 0
        # crude tracker for Ctrl-modified shortcuts
        self._ctrl_down = False
        # for "time before closing a tab" we treat the most recent tab open
        # OR a tab switch as the start of the "spent on this tab" timer
        self._last_tab_focus = 0.0

    def _on_focus_poll(self):
        if not self.recording or not _WIN:
            return
        try:
            hwnd = user32.GetForegroundWindow() or 0
        except Exception:
            return
        if hwnd and hwnd != self._last_focus_hwnd:
            if self._last_focus_hwnd:
                self._app_switch_times.append(time.time())
            self._last_focus_hwnd = hwnd

    def _cleanup_hooks(self):
        if self._kb_hook:
            try:
                user32.UnhookWindowsHookEx(self._kb_hook)
            except Exception:
                pass
            self._kb_hook = None
        if self._ms_hook:
            try:
                user32.UnhookWindowsHookEx(self._ms_hook)
            except Exception:
                pass
            self._ms_hook = None
        self._kb_proc = None
        self._ms_proc = None

    def _save_averages(self):
        scroll_iv  = _avg(_intervals(self._scroll_times))
        scroll_amt = _avg(self._scroll_deltas)
        tab_sw_iv  = _avg(_intervals(self._tab_switch_times))
        app_sw_iv  = _avg(_intervals(self._app_switch_times))

        # "time before closing a tab" = interval between last focus event
        # (open or switch) and the corresponding close, bounded by MAX_GAP.
        closes = self._tab_close_times
        opens  = sorted(self._tab_open_times + self._tab_switch_times)
        before_close = []
        for c in closes:
            prior = [t for t in opens if t < c]
            if prior:
                d = c - prior[-1]
                if 0 < d < MAX_GAP_SECS:
                    before_close.append(d)

        samples = (len(self._scroll_times) + len(self._tab_switch_times)
                   + len(self._tab_open_times) + len(self._tab_close_times)
                   + len(self._app_switch_times))

        self.config.set(samples,              "learning", "samples")
        self.config.set(round(scroll_iv, 3),  "learning", "avg_scroll_interval")
        self.config.set(round(scroll_amt, 1), "learning", "avg_scroll_amount")
        self.config.set(round(tab_sw_iv, 3),  "learning", "avg_tab_switch_interval")
        self.config.set(round(app_sw_iv, 3),  "learning", "avg_app_switch_interval")
        self.config.set(round(_avg(before_close), 3),
                                              "learning", "avg_time_before_close")

    # ---- hook callbacks (FAST — no Python exceptions, always pass thru) - #
    def _on_kb(self, nCode, wParam, lParam):  # noqa: N803
        try:
            if nCode == 0:
                kb = ctypes.cast(lParam, ctypes.POINTER(_KBDLLHOOKSTRUCT)).contents
                vk = kb.vkCode
                if wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                    if vk in (VK_CONTROL, VK_LCONTROL, VK_RCONTROL):
                        self._ctrl_down = True
                    elif self._ctrl_down:
                        now = time.time()
                        if vk == VK_TAB:
                            self._tab_switch_times.append(now)
                            self._last_tab_focus = now
                        elif vk == VK_T:
                            self._tab_open_times.append(now)
                            self._last_tab_focus = now
                        elif vk == VK_W:
                            self._tab_close_times.append(now)
                elif wParam in (WM_KEYUP, WM_SYSKEYUP):
                    if vk in (VK_CONTROL, VK_LCONTROL, VK_RCONTROL):
                        self._ctrl_down = False
        except Exception:
            pass   # NEVER let an exception propagate to C++
        return user32.CallNextHookEx(self._kb_hook or 0, nCode, wParam, lParam)

    def _on_ms(self, nCode, wParam, lParam):  # noqa: N803
        try:
            if nCode == 0 and wParam == WM_MOUSEWHEEL:
                ms = ctypes.cast(lParam, ctypes.POINTER(_MSLLHOOKSTRUCT)).contents
                # mouseData high word is the signed wheel delta
                delta = ctypes.c_short((ms.mouseData >> 16) & 0xFFFF).value
                self._scroll_times.append(time.time())
                self._scroll_deltas.append(abs(int(delta)))
        except Exception:
            pass
        return user32.CallNextHookEx(self._ms_hook or 0, nCode, wParam, lParam)
