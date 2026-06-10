# Automator

Windows background automation utility. Lives in the system tray, runs jobs
on global hotkeys. Offline, single .exe.

## Features

- **Terminator** — auto-close programs on a countdown (HH:MM:SS) or clock
  time. Optional after-action: shut down / restart / sleep / log off.
- **Go With Loop** — drive any single program (Chrome by default) with
  per-action timed scrolls and tab cycling. Per-action toggle switches.
  Modes: Manual, Randomizer, Humanizer (uses learned rhythm).
- **Learning** — records your real input rhythm (wheel scrolls + Ctrl+Tab /
  Ctrl+T / Ctrl+W) via Win32 low-level hooks; Humanizer mode replays the
  averages.
- **Helper (AI)** — offline chat helper that answers questions about every
  feature from a hand-written knowledge base.
- **Flip time picker** — Windows-Clock-style HH:MM:SS / HH:MM AM/PM with
  arrows + click-and-type (no scroll-wheel).
- **Hotkey recorder** — click and press 3+ keys; covers F1–F24, numpad,
  symbols, Enter, Print, etc.
- **Liquid-glass UI** — translucent panels, accordion settings, multi-monitor,
  Windows snap layouts.

## Run from source

```cmd
pip install -r requirements.txt
python run.py
```

## Build a single-file .exe

```cmd
pip install pyinstaller
python build.py
```

Output: `dist/Automator.exe`

Flags:

- `--clean` — wipe `build/` and `dist/` before building.
- `--debug` — keep a console window for crash traces.

## Build the Windows installer (`AutomatorSetup.exe`)

The installer is the polished thing you upload to your site. End users
download it, double-click, accept the licence, pick an install folder,
and the installer:

- copies `Automator.exe` into `Program Files\Automator` (or wherever they
  chose);
- offers optional shortcuts (Desktop, Start-Menu, Windows-startup);
- registers an entry in *Add or remove programs* for clean uninstall;
- offers to launch Automator immediately.

**One-time setup:**

1. `pip install pyinstaller`
2. Install Inno Setup 6 — https://jrsoftware.org/isdl.php

**Then, every release:**

```cmd
python build_installer.py
```

This runs PyInstaller, then Inno Setup, and produces
`dist/AutomatorSetup.exe`. Upload that single file.

Flags:

- `--rebuild` — force a fresh PyInstaller build of `Automator.exe`.
- `--iscc PATH` — explicit path to Inno's `ISCC.exe` (auto-detected otherwise).

To customise the installer (publisher name, install dir, etc.) edit
`installer/installer.iss`. To change the licence text shown during install,
edit `installer/LICENSE.txt`.

## Project layout

```
F:/Project
├── run.py                  # launcher
├── build.py                # PyInstaller wrapper      → dist/Automator.exe
├── build_installer.py      # PyInstaller + Inno Setup → dist/AutomatorSetup.exe
├── automator.spec          # PyInstaller spec (bundles icon/)
├── icon/                   # tray icon pool (random pick at launch)
├── installer/
│   ├── installer.iss       # Inno Setup script (editable)
│   └── LICENSE.txt         # licence shown during install (editable)
└── flow_app/
    ├── app.py              # MainWindow + main()
    ├── config.py           # %APPDATA%/Automator/config.json
    ├── theme.py            # light/dark palettes + QSS
    ├── widgets.py          # Sidebar, TitleBar, ToggleSwitch,
    │                       # CollapsibleSection, HotkeyRecorder
    ├── icons.py            # inline-SVG icon library
    ├── clock_widgets.py    # AnalogClock, CountdownRing
    ├── clock_editor.py     # FlipColumn, FlipTimePicker, CompactFlipSpin
    ├── hotkeys.py          # Win32 RegisterHotKey backend
    ├── terminator.py       # Terminator engine
    ├── loop_engine.py      # Go With Loop engine (SendInput)
    ├── learning_engine.py  # WH_KEYBOARD_LL + WH_MOUSE_LL recorder
    ├── procutil.py         # process suspend / resume / soft-close / kill
    ├── pages.py            # all dashboard pages
    ├── assets.py           # tray icon picker
    └── author.py           # << EDIT THIS for your name / bio / socials
```

## Author / social

Open `flow_app/author.py` and edit the `AUTHOR` dict — name, title, bio,
contact, and the `social` list. Entries with a non-empty URL appear as
clickable round icons on the **About** page. Empty URLs are hidden.

## Tested with

- Windows 10 / 11
- Python 3.14
- PyQt6 6.11
- psutil 5.x
