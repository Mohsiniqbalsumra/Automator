# Flow | Whisper — Specification

> Working name. A **Windows background automation utility** — installed from a website,
> runs in the system tray, and performs jobs triggered by global keyboard shortcuts.
> **Not online.** Single installable `.exe`.

---

## Global shortcuts (all remappable in Settings)

| Shortcut | Action |
|---|---|
| `Ctrl + Alt + 1` | **Terminator** — arm the timer (background) |
| `Ctrl + Alt + 2` | **Go With Loop** — start Chrome automation (background) |
| `Ctrl + Alt + 3` | Open dashboard → **Your Data** section |
| `Ctrl + Alt + +` | **Start learning** |
| `Ctrl + Alt + -` | **Stop learning** |
| `Ctrl + Alt + 0` | **Instantly stop** all Loop / Humanizer actions |
| `Ctrl + Alt + \`` | **Show dashboard** |

Any shortcut that **opens the dashboard** (`Ctrl+Alt+3`, `Ctrl+Alt+\``, tray "Show")
first sends a **soft-stop (pause, not quit)** to the Terminator target, then shows the window.

---

## 1. Terminator  (`Ctrl + Alt + 1`)
- Target chosen by **Browse → select .exe**; **multiple targets** supported (saved list).
- Two ways to set the time:
  - **Clock** — a time of day (alarm style).
  - **Countdown** — a duration from when the shortcut is pressed.
- On trigger → at the set time: **soft close** target → **wait** (default soft-close wait, configurable 1–2 min) → **force-kill** if still running.
- Time is saved and reused until changed.
- Safety: a **protected list** of programs that may never be force-killed.

## 2. Go With Loop  (`Ctrl + Alt + 2`)  — Chrome
- **7 actions, each on its own timer ("every X seconds")**, all running at once.
  Intervals are **kept distinct** so two actions never fire together.
  1. scroll up 2. scroll down 3. scroll left 4. scroll right
  5. change tab 6. **open new tab** 7. close tab
- **Scroll amount & speed** configurable.
- Flow: press shortcut → **click the Chrome window** → it maximizes + comes to front → takes over. If Chrome is closed, the app opens it.
- Always keeps a **minimum of 4 tabs** open (reopens as the close-tab action removes them); custom homepage loads in new tabs.
- Modes: **Manual** (timers), **Randomizer** (jitters timing/amount within a range), **Humanizer** (uses learned data, hides the manual timers).

## 3. Learning  (`Ctrl + Alt + +` / `Ctrl + Alt + -`)
- Records in the **background**: time between scrolls, scroll amount, tab-switch frequency, time-before-close.
- Saved locally. **Humanizer** replays the **average** of the learned data.

## 4. Your Data  (`Ctrl + Alt + 3`)
- Dashboard section showing the continuously-tracked learning data live.

## 5. Settings
- Remap every hotkey (with conflict detection) · launch at startup · start minimized / tray behavior ·
  Terminator targets + protected list · default soft-close wait · scroll amount/speed + Randomizer range ·
  light/dark theme · pre-kill warning · view/reset learned data · activity log · export/import + update check.

---

## Architecture
- **PyQt6** — dashboard UI + system tray.
- **keyboard** — global hotkeys (fire while hidden).
- **psutil + pywin32** — process enumerate / soft-close (WM_CLOSE) / suspend / force-kill; Chrome window control.
- **pynput** — scroll + Ctrl+Tab / Ctrl+W / Ctrl+T simulation.
- Settings + learned data stored as JSON in `%APPDATA%\FlowWhisper\`.
- Packaged with **PyInstaller** (+ installer) → single `.exe`.

## Build phases
1. **Foundation** ✅ — tray, global-hotkey system, collapsible dashboard with section routing, settings save/load, light/dark theme. *(BOTH option removed.)*
2. **Terminator** ✅ — Clock + Countdown UI, target browse/multi-list, soft-close (WM_CLOSE) → wait (+ warning) → force-kill, built-in + user protected list, suspend/resume target on dashboard open/hide. Detailed Terms/About/Manual/Founder pages.
3. **Go With Loop** — 7 timers, Randomizer, Chrome open/focus/tabs, scroll + tab simulation.
4. **Learning + Humanizer** — background recorder, averages, Humanizer playback.
5. **Polish + packaging** — activity log, export/import, update check, build `.exe` + installer.
