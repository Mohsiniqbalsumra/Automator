"""
Global hotkey manager — uses Windows RegisterHotKey API.

No extra threads: hotkeys are registered on the main-window HWND and Windows
delivers WM_HOTKEY messages straight into Qt's event loop.  The MainWindow's
nativeEvent() calls HotkeyManager.dispatch() whenever a WM_HOTKEY arrives.

Works with Python 3.14+ because it uses ctypes/Win32 directly instead of the
third-party `keyboard` library (which crashes on Python ≥3.14).
"""

import ctypes
import sys
from PyQt6.QtCore import QObject, pyqtSignal

# ---------------------------------------------------------------------------
# Virtual-key map – extend as needed
_VK: dict = {
    # digits
    **{str(n): 0x30 + n for n in range(10)},
    # letters
    **{chr(c): 0x41 + (c - ord('a')) for c in range(ord('a'), ord('z') + 1)},
    # function keys F1–F24
    **{f"f{n}": 0x6F + n for n in range(1, 25)},
    # numpad digits
    **{f"num{n}": 0x60 + n for n in range(10)},
    # special / OEM
    'plus':      0xBB, '+': 0xBB, '=':  0xBB,
    'minus':     0xBD, '-': 0xBD,
    '`':         0xC0, 'grave': 0xC0,
    'space':     0x20, 'tab':   0x09, 'enter': 0x0D,
    'backspace': 0x08, 'delete': 0x2E, 'insert': 0x2D,
    'home':      0x24, 'end':   0x23,
    'pageup':    0x21, 'pagedown': 0x22,
    'up':        0x26, 'down':  0x28, 'left':   0x25, 'right': 0x27,
    # symbols
    ';':         0xBA, ',':     0xBC, '.':     0xBE,
    '/':         0xBF, '\\':    0xDC,
    '[':         0xDB, ']':     0xDD, "'":     0xDE,
    # lock / system
    'capslock':  0x14, 'numlock': 0x90, 'scrolllock': 0x91,
    'pause':     0x13, 'printscreen': 0x2C,
    # numpad operators
    'numplus':     0x6B, 'numminus':   0x6D,
    'nummultiply': 0x6A, 'numdivide':  0x6F, 'numdecimal': 0x6E,
}

MOD_ALT      = 0x0001
MOD_CTRL     = 0x0002
MOD_SHIFT    = 0x0004
MOD_WIN      = 0x0008
MOD_NOREPEAT = 0x4000   # don't repeat when held


def _parse(combo: str):
    """'ctrl+alt+1' → (mods|MOD_NOREPEAT, vk_code) or None."""
    mods, vk = 0, None
    for part in combo.lower().split('+'):
        part = part.strip()
        if part in ('ctrl', 'control'):
            mods |= MOD_CTRL
        elif part == 'alt':
            mods |= MOD_ALT
        elif part == 'shift':
            mods |= MOD_SHIFT
        elif part in ('win', 'super', 'meta'):
            mods |= MOD_WIN
        elif part in _VK:
            vk = _VK[part]
        elif len(part) == 1:
            vk = ord(part.upper())
    return None if vk is None else (mods | MOD_NOREPEAT, vk)


# ---------------------------------------------------------------------------
class HotkeyManager(QObject):
    triggered = pyqtSignal(str)   # action name on WM_HOTKEY
    failed    = pyqtSignal(str)   # human-readable registration error

    def __init__(self):
        super().__init__()
        self._hwnd: int     = 0
        self._reg:  dict    = {}   # hot_id → action
        self._next_id: int  = 100  # start away from 0 to avoid conflicts

    # ------------------------------------------------------------------ API
    @property
    def available(self) -> bool:
        return sys.platform == "win32" and self._hwnd != 0

    def set_hwnd(self, hwnd: int):
        self._hwnd = hwnd

    def apply(self, mapping: dict):
        """Register {action: combo} mapping, replacing the previous one."""
        self.clear()
        if sys.platform != "win32" or not self._hwnd:
            self.failed.emit("Global hotkeys require Windows and a visible window.")
            return
        u32 = ctypes.windll.user32
        for action, combo in mapping.items():
            if not combo:
                continue
            parsed = _parse(combo)
            if not parsed:
                self.failed.emit(f"Cannot parse hotkey combo: '{combo}'")
                continue
            mods, vk = parsed
            hid = self._next_id
            self._next_id += 1
            if u32.RegisterHotKey(self._hwnd, hid, mods, vk):
                self._reg[hid] = action
            else:
                err = ctypes.GetLastError()
                self.failed.emit(
                    f"Could not register '{combo}' for {action} (Win32 error {err})")

    def dispatch(self, hot_id: int):
        """Called by MainWindow.nativeEvent on WM_HOTKEY."""
        action = self._reg.get(hot_id)
        if action:
            self.triggered.emit(action)

    def clear(self):
        if sys.platform != "win32" or not self._hwnd:
            self._reg.clear()
            return
        u32 = ctypes.windll.user32
        for hid in list(self._reg):
            u32.UnregisterHotKey(self._hwnd, hid)
        self._reg.clear()
