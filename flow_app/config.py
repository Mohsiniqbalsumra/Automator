"""
Configuration: load / save settings to %APPDATA%\\FlowWhisper\\config.json
plus the Windows "launch at startup" helper.
"""

import os
import sys
import copy
import json

APP_NAME = "Automator"        # display name
APP_ID = "Automator"          # folder name / registry id


def config_dir() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = os.path.join(base, APP_ID)
    os.makedirs(path, exist_ok=True)
    return path


CONFIG_PATH = os.path.join(config_dir(), "config.json")

# --------------------------------------------------------------------------- #
#  Default settings (also documents the full schema)                          #
# --------------------------------------------------------------------------- #
DEFAULTS = {
    "theme": "system",                      # light | dark | system (follow Windows)

    "hotkeys": {
        "terminator":     "ctrl+alt+1",     # arm the terminator timer
        "loop":           "ctrl+alt+2",     # start the Chrome loop
        "your_data":      "ctrl+alt+3",     # open dashboard -> Your Data
        "learning_start": "ctrl+alt+plus",  # start learning
        "learning_stop":  "ctrl+alt+-",     # stop learning
        "stop_all":       "ctrl+alt+0",     # instantly stop all actions
        "show_dashboard": "ctrl+alt+`",     # open the dashboard
    },

    "behavior": {
        "launch_at_startup": False,
        "start_minimized":   False,
        "close_to_tray":     True,
        "minimize_to_tray":  True,
        "warn_before_kill":  True,
        "warn_seconds":      60,
    },

    "terminator": {
        "targets": [],                      # list of {"name":..., "path":...}
        "protected": [],                    # exe names that must never be force-killed
        "label": "",                        # optional friendly name for this timer
        "mode": "countdown",                # countdown | clock
        "clock_time": "23:00",
        "countdown_seconds": 2700,          # 45 min
        "soft_close_wait": 90,              # seconds between soft-close and force-kill
        "after_action": "none",             # none | shutdown | restart | sleep | logoff
    },

    "notifications": {
        "enabled": True,                    # master switch
        "terminator": True,                 # terminator events
        "loop": True,                       # loop events
        "learning": True,                   # learning events
        "duration_ms": 3000,
        "custom_title": "",                 # if set, overrides notification titles
        "custom_message": "",               # if set, overrides notification bodies
    },

    "loop": {
        # interval (seconds) per action - kept DISTINCT so they never fire together
        "intervals": {
            "scroll_down": 3,
            "scroll_up": 7,
            "scroll_left": 11,
            "scroll_right": 13,
            "change_tab": 17,
            "open_tab": 19,
            "close_tab": 23,
        },
        # per-action enable: untick to skip an action without changing its interval
        "actions_enabled": {
            "scroll_down":  True,
            "scroll_up":    True,
            "scroll_left":  False,
            "scroll_right": False,
            "change_tab":   True,
            "open_tab":     True,
            "close_tab":    True,
        },
        # ONE OR MORE target windows to drive.  When `multi_target_enabled`
        # is False, ONLY the first entry is used and the loop never rotates.
        # When True, the engine round-robins through every live target,
        # honouring each target's `stay_secs`.  Default: just Chrome, off.
        "multi_target_enabled": False,
        "targets": [
            {"name": "Google Chrome", "exe": "chrome.exe",
             "class": "Chrome_WidgetWin_1", "stay_secs": 30},
        ],
        "scroll_amount": 400,               # wheel units per scroll
        "scroll_speed": 1.0,
        "min_tabs": 4,                      # keep at least this many tabs open
        "mode": "manual",                   # manual | randomizer | humanizer
        "randomizer_range": 0.4,            # +/- 40%
    },

    "learning": {
        "samples": 0,
        "avg_scroll_interval": 0.0,
        "avg_scroll_amount": 0.0,
        "avg_tab_switch_interval": 0.0,
        "avg_app_switch_interval": 0.0,
        "avg_time_before_close": 0.0,
    },
}


def _deep_merge(base: dict, override: dict) -> dict:
    """Merge saved settings over defaults so new keys always appear."""
    out = copy.deepcopy(base)
    for key, val in (override or {}).items():
        if isinstance(val, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], val)
        else:
            out[key] = val
    return out


class Config:
    def __init__(self):
        self.data = copy.deepcopy(DEFAULTS)
        self.load()

    def load(self) -> dict:
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                disk = json.load(f)
            self.data = _deep_merge(DEFAULTS, disk)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            self.data = copy.deepcopy(DEFAULTS)
            self.save()
        return self.data

    def save(self):
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
        except OSError:
            pass

    def get(self, *path, default=None):
        cur = self.data
        for key in path:
            if isinstance(cur, dict) and key in cur:
                cur = cur[key]
            else:
                return default
        return cur

    def set(self, value, *path):
        cur = self.data
        for key in path[:-1]:
            cur = cur.setdefault(key, {})
        cur[path[-1]] = value
        self.save()

    def reset(self):
        self.data = copy.deepcopy(DEFAULTS)
        self.save()


# --------------------------------------------------------------------------- #
#  Launch-at-startup (Windows registry Run key)                               #
# --------------------------------------------------------------------------- #
def _startup_command() -> str:
    if getattr(sys, "frozen", False):           # packaged .exe
        return f'"{sys.executable}"'
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    runner = pyw if os.path.exists(pyw) else sys.executable
    entry = os.path.abspath(sys.argv[0]) if sys.argv and sys.argv[0] else ""
    return f'"{runner}" "{entry}"'


def windows_is_dark() -> bool:
    """True if Windows is currently in dark mode (apps)."""
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        winreg.CloseKey(key)
        return val == 0
    except Exception:
        return False


def resolve_theme(name: str) -> str:
    """Map a theme preference (light|dark|system) to an actual palette name."""
    if name == "system":
        return "dark" if windows_is_dark() else "light"
    return "dark" if name == "dark" else "light"


def set_launch_at_startup(enabled: bool) -> bool:
    try:
        import winreg
    except ImportError:
        return False
    run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, run_key)
        try:
            if enabled:
                winreg.SetValueEx(key, APP_ID, 0, winreg.REG_SZ, _startup_command())
            else:
                try:
                    winreg.DeleteValue(key, APP_ID)
                except FileNotFoundError:
                    pass
            return True
        finally:
            winreg.CloseKey(key)
    except OSError:
        return False
