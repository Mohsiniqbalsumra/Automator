"""
Process control helpers for the Terminator.

- find target processes by .exe path (or name fallback)
- soft close   -> post WM_CLOSE to the process's visible windows (graceful)
- force kill    -> psutil kill
- suspend/resume -> pause/unpause a process (used for "stop, not quit")

Uses psutil + ctypes (user32) so no pywin32 dependency is required.
"""

import os
import sys
import psutil

WM_CLOSE = 0x0010

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes
    _user32 = ctypes.windll.user32
    _EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
else:                                   # pragma: no cover - dev convenience
    _user32 = None

# Programs we refuse to force-kill, on top of the user's protected list.
CRITICAL = {
    "system", "system idle process", "registry", "memory compression",
    "smss.exe", "csrss.exe", "wininit.exe", "winlogon.exe", "services.exe",
    "lsass.exe", "svchost.exe", "dwm.exe", "fontdrvhost.exe", "explorer.exe",
    "taskmgr.exe", "python.exe", "pythonw.exe",
}


def _norm(path: str) -> str:
    try:
        return os.path.normcase(os.path.abspath(path))
    except Exception:
        return path or ""


def is_protected(name: str, user_list) -> bool:
    n = (name or "").lower()
    if n in CRITICAL:
        return True
    return n in {str(x).lower() for x in (user_list or [])}


def find_target_processes(targets):
    """targets: list of {'name':.., 'path':..}. Returns matching psutil.Process list."""
    want_paths = {_norm(t["path"]) for t in targets if t.get("path")}
    want_names = {(t.get("name") or "").lower() for t in targets if t.get("name")}
    found = []
    for p in psutil.process_iter(["pid", "name", "exe"]):
        try:
            exe = p.info.get("exe")
            name = (p.info.get("name") or "").lower()
            if exe and _norm(exe) in want_paths:
                found.append(p)
            elif name and name in want_names:
                found.append(p)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return found


def soft_close(proc) -> bool:
    """Ask the process to close gracefully (WM_CLOSE to its visible windows)."""
    if _user32 is None:
        return False
    pid = proc.pid
    posted = []

    def _cb(hwnd, _lparam):
        wpid = wintypes.DWORD()
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(wpid))
        if wpid.value == pid and _user32.IsWindowVisible(hwnd):
            _user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
            posted.append(hwnd)
        return True

    try:
        _user32.EnumWindows(_EnumWindowsProc(_cb), 0)
    except Exception:
        return False
    return bool(posted)


def force_kill(proc) -> bool:
    try:
        proc.kill()
        return True
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False


def is_alive(proc) -> bool:
    try:
        return proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False


def suspend(proc) -> bool:
    try:
        proc.suspend()
        return True
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False


def resume(proc) -> bool:
    try:
        proc.resume()
        return True
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False
