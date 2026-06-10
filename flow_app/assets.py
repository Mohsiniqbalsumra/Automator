"""Locate the bundled icon/ folder and pick a random tray icon at launch."""

import os
import sys
import random

from PyQt6.QtGui import QIcon

from .icons import svg_icon

_EXTS = (".ico", ".png", ".jpg", ".jpeg", ".bmp", ".svg")


def icon_dir() -> str:
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "icon")


def list_icons() -> list:
    d = icon_dir()
    if not os.path.isdir(d):
        return []
    return [os.path.join(d, f) for f in sorted(os.listdir(d))
            if f.lower().endswith(_EXTS)]


def default_icon() -> QIcon:
    return svg_icon("automator", "#E8743B", 64, 2.0)


def app_icon() -> QIcon:
    """A stable window / taskbar icon (first icon file, else generated)."""
    files = list_icons()
    if files:
        ic = QIcon(files[0])
        if not ic.isNull():
            return ic
    return default_icon()


def random_tray_icon() -> QIcon:
    """A randomly chosen tray icon from the icon/ folder (any count)."""
    files = list_icons()
    random.shuffle(files)
    for path in files:
        ic = QIcon(path)
        if not ic.isNull():
            return ic
    return default_icon()
