# Automator — project notes for Claude

## What this is
A **Windows background automation utility** (formerly "Flow | Whisper").
Installed from a website, lives in the system tray, runs jobs via global hotkeys.
**Offline / local-only.** Packaged as a single `.exe`. Built with Python + PyQt6.

## Standing rules (ALWAYS follow)
- **App name is `Automator`.** (`APP_NAME` / `APP_ID` in `flow_app/config.py`.)
- **Whenever a feature is added or changed, update the in-app `Terms and conditions`,
  `About`, and `More info` / `Manual` pages accordingly** (in `flow_app/pages.py`).
- Settings should use **dropdowns** where possible (user picks their option).
- Keep the **liquid-glass** aesthetic (translucent panels, soft shadows, hover lift).
- Never name a Qt signal `event` (shadows `QObject.event()` → hard crash).
- Tray icon is chosen **randomly** at launch from the `icon/` folder (any count).

## Run / test
- Launch: `python run.py`  (from `F:\Project`)
- Headless test pattern: set `QT_QPA_PLATFORM=offscreen` and `FLOW_SAFE=1`,
  isolate config with a temp `APPDATA`.

## Build phases
1. Foundation ✅   2. Terminator ✅   2.5 Redesign ✅
3. Go With Loop (any app) ✅ + Helper AI ✅ + Hotkey recorder ✅ + Accordion ✅
4. Learning + Humanizer ✅
5. Packaging (.exe) ✅ — `automator.spec` + `build.py` ready; user runs
   `pip install pyinstaller && python build.py`
Current version: **0.5.0**.

## v0.5.5 — installer hardened uninstall (Jun 9 2026)
- ✅ Built **`dist\Automator.exe`** (37.2 MB single-file) via PyInstaller.
- ✅ Built **`dist\AutomatorSetup.exe`** (38.9 MB single-file) via
  PyInstaller + Inno Setup 6.
- ✅ Hardened uninstaller (`installer/installer.iss [Code]`):
  - `InitializeUninstall` — `taskkill /F /IM Automator.exe` before file
    deletion so the .exe isn't locked.
  - `CurUninstallStepChanged(usPostUninstall)`:
    - Removes the `HKCU\…\CurrentVersion\Run` "Automator" value (if the
      user enabled "Launch at Windows startup" inside the app).
    - Prompts "Also delete your Automator settings and learned data?" —
      YES wipes `%APPDATA%\Automator` for a 100% clean removal, NO
      keeps it for reinstall.
- 🐛 Inno preprocessor pitfall: `#13#10` (CRLF literal in Pascal) at the
  START of a line is parsed as a `#` preprocessor directive. Keep every
  `#13#10` on the same line as its preceding string.  Recorded in this
  file so we don't redo it.

## v0.5.4 — shortcut + notification audit (Jun 8 2026)
- 🛡 **Notifications disabled now means TOTALLY disabled.** Two paths were
  bypassing the master `notifications.enabled` gate by calling
  `self.tray.showMessage` directly:
  - `MainWindow.closeEvent` ("Still running in the tray…") — now routes
    through `self.notify()`.
  - `main()` start-minimized welcome — now routes through `win.notify()`.
  Smoke test verifies: with master OFF, ZERO toasts fire from any path
  (every shortcut handler, close-to-tray banner, welcome, plain notify).
- ✅ **Shortcut wiring verified end-to-end**: every key in `HK_LABELS` has
  a matching handler in `MainWindow.on_hotkey`; every default combo in
  `config.hotkeys` parses to a real Win32 VK in `hotkeys._VK`.

## v0.5.3 — optional multi-target + Inno Setup installer (Jun 8 2026)
- ✅ **`loop.multi_target_enabled`** (new config key, default `False`): when
  off, the engine uses ONLY the first configured target and never rotates;
  when on, all targets rotate.  `LoopEngine.start()` slices
  `targets_cfg = targets_cfg[:1]` when the flag is off.
- ✅ **LoopPage toggle** (`multi_switch`): clickable whole-row `_ToggleRow`
  at the top of the Targets section.  `_ToggleRow` was extended to accept
  `picker=None` so it works for switch-only rows too.
- ✅ **Inno Setup installer** (Phase 5 polished):
  - `installer/installer.iss` — Inno Setup 6 script with licence page,
    install-dir picker, optional desktop / startup shortcuts, automatic
    `taskkill` of any running `Automator.exe` before overwriting, an
    uninstaller entry in Add/Remove Programs, post-install launch option.
    AppId is a fixed GUID so future updates upgrade in place.
  - `installer/LICENSE.txt` — terms shown during install (matches the
    in-app Terms & Conditions, but plain-text).
  - `build_installer.py` — end-to-end wrapper: calls `build.py`
    (PyInstaller) if `dist/Automator.exe` is missing, auto-detects
    `ISCC.exe` in standard paths or via `--iscc PATH`, then compiles
    `dist/AutomatorSetup.exe`.
  - `README.md` updated with the full installer build flow.

## v0.5.2 — loop focus + per-target stay + learning hook fix (Jun 8 2026)
- 🛑 **CRITICAL FIX — Learning hook Win32 error 126** (`learning_engine.py`):
  `kernel32.GetModuleHandleW` was being called without an explicit `restype`,
  so ctypes truncated the 64-bit HMODULE to 32-bit → `SetWindowsHookExW` got
  an invalid module handle → ERROR_MOD_NOT_FOUND on every Start.  Fix: set
  `argtypes=[LPCWSTR]` and `restype=HMODULE`.  Same fix applied implicitly
  to `GetForegroundWindow.restype = HWND` for the new app-switch poller.
- ✅ **PostMessage scrolls** (`loop_engine.scroll`): wheel events now go
  straight to the target HWND via `PostMessage(WM_MOUSEWHEEL)` — no longer
  routed via the focused window, which is why scrolls "got stuck" after the
  loop's tab actions stole focus.  Cursor position is irrelevant.
- ✅ **Better focus_window**: only `SW_RESTORE` if the window is iconified
  (`IsIconic` check) — a maximised target stays maximised when the loop
  brings it forward.  Adds the phantom-ALT trick + `AttachThreadInput`
  fallback for stubborn focus changes.
- ✅ **`_on_timer` re-arm bug fixed**: previously, if `_rotate_target`
  couldn't restore a live HWND on that tick, the action returned early
  and was never rescheduled → action silently died forever.  Now ALWAYS
  re-arms while `self.running` is True.
- ✅ **Per-target stay duration**: each target dict now carries its own
  `stay_secs` field.  `_rotate_target` reads it and restarts the
  single-shot `_switch_timer` for the next target.  Global
  `loop.switch_after_secs` config key REMOVED.
- ✅ **LoopPage per-row picker**: each target row now has its own
  `CompactFlipSpin` showing "Stay 30 s" — saves to `targets[i].stay_secs`.
  No global switch picker.
- ✅ **Learning tracks app switches** (foreground-window poller):
  `LearningEngine._focus_poll` (QTimer, 300 ms) reads
  `user32.GetForegroundWindow()` and records HWND transitions.  Captures
  Alt+Tab, taskbar clicks, anything that changes the foreground.  Stored
  as `learning.avg_app_switch_interval`.
- ✅ **LearningPage / YourDataPage**: new "App switches" live counter and
  "Avg. time between app switches" stat row.

## v0.5.1 — multi-target loop (Jun 8 2026)
- ✅ **`loop.targets` is now a LIST** (`config.py`): list of `{name, exe, class}`
  dicts. Default is one Chrome entry. Old `loop.target` (singular) removed.
- ✅ **`loop.switch_after_secs`**: round-robin interval between targets.
  `0` = no rotation (stay on first live target).
- ✅ **`LoopEngine` refactor**:
  - `_targets` is `[(hwnd, name), …]`; `_hwnd` / `_opened` are now properties
    that read from the current index.
  - `_opened_per_target` tracks per-target tab counter so the safe-tabs rule
    can't get confused across targets.
  - `_switch_timer` rotates `_cur_idx` and re-focuses the new target.
  - Dead-target handling: `_on_timer` and `_rotate_target` drop HWNDs whose
    window has been closed; stop the loop if none survive.
  - Start message reports how many of the configured targets are live
    (and which were skipped).
- ✅ **LoopPage UI**: list of targets with remove-per-row + "Add target…" +
  "Reset to Chrome only" + a CompactFlipSpin for the switch interval.
- ✅ **Avatar fallback** (`icons.svg_pixmap`): falls back to "user" glyph
  when an unknown name is passed (so user-edited `author.py` with a custom
  `avatar` tag doesn't render blank).

## v0.5 (Jun 8 2026) — Learning, Humanizer, packaging
- ✅ **`learning_engine.py` (new)**: installs `WH_KEYBOARD_LL` + `WH_MOUSE_LL`
  via ctypes on the main thread (no extra Python thread → safe on 3.14).
  Records mouse-wheel intervals + magnitude, Ctrl+Tab / Ctrl+T / Ctrl+W.
  Hook callbacks are wrapped in try/except so a Python exception NEVER
  reaches C++ (would access-violate).  `MAX_GAP_SECS = 60` drops AFK
  intervals from averages.  Persists `learning.samples`, `avg_scroll_interval`,
  `avg_scroll_amount`, `avg_tab_switch_interval`, `avg_time_before_close`.
- ✅ **Humanizer mode** (`loop_engine.LoopEngine._interval_ms`): maps each
  action to a learned average via `_HUMANIZER_MAP`; falls back to the user's
  manual interval when no learned data exists; applies a soft ±20% jitter.
- ✅ **LearningPage rewritten**: real Start/Stop button (wired to engine),
  live counts grid refreshed every 1s, privacy notice. Hotkeys
  `learning_start` / `learning_stop` drive the same engine.
- ✅ **Wheel ignored on EVERY picker**: `_NoWheelSpinBox` base class; both
  `_FlipSpinBox` and `CompactFlipSpin` inherit it; FlipColumn and
  CompactFlipSpin also override `wheelEvent` at the container level. Arrows
  + click-and-type only.
- ✅ **Big toggle hit area** (`_ToggleRow` in pages.py): the whole row is a
  clickable QFrame with a hover style; click anywhere except over the
  picker toggles the switch. Cursor is pointer over the row.
- ✅ **AI chat layout rewritten** (`AIHelperPage` now subclasses QWidget, not
  Page): header + scrollable thread + STICKY input bar at the bottom. The
  scroll auto-scrolls to the new message. Suggestion chips disappear after
  the user sends their first message (`_first_sent` flag, frame is hidden).
- ✅ **After-action warning**: picking shutdown/restart/sleep/logoff in the
  Terminator dropdown now pops a `QMessageBox.Warning` with action-specific
  copy. Cancel reverts the combo via `blockSignals` so we don't loop.
- ✅ **Packaging (Phase 5)**: `automator.spec` excludes Qt modules we don't
  use (WebEngine, QML, Quick, Multimedia, Network) for a smaller exe;
  bundles `icon/`. `build.py` is a thin wrapper with `--clean` and
  `--debug` flags. `README.md` covers the build flow.

## v0.4 (Jun 8 2026) — UX overhaul
- ✅ **Helper AI** (`AIHelperPage`): chat-style page (`/Helper (AI)` footer entry).
  Offline keyword matcher over a hand-written `HELPER_KB` of 14 Q&A entries.
  Replaced the old static `ManualPage`. `MoreInfoPage` and `FounderPage` were
  merged into `AboutPage` (founder section + helper card live there now).
- ✅ **Flip picker now typeable** (`clock_editor.py`): `FlipColumn` rebuilt around
  `QSpinBox` — chevrons + wheel + click-and-type. Added `mode="ms"` for MM:SS
  (used by soft-close-wait and warn-seconds). Pitfall recorded: ON PYQT6 6.11
  the `_fmt`/`_ifmt` callables MUST be assigned BEFORE `super().__init__()` —
  QSpinBox's base ctor invokes `textFromValue()` internally and an
  AttributeError raised in a Python virtual called from C++ access-violates.
- ✅ **`HotkeyRecorder`** widget (`widgets.py`): click → grabs keyboard, captures
  min-3 keys ending with a non-modifier, Esc cancels. Replaces the QLineEdit
  shortcut row + Save button in Settings (auto-save on commit; live conflict
  check refuses duplicate combos and resets the rejected recorder).
- ✅ **`CollapsibleSection`** (`widgets.py`): Settings is now an accordion —
  Appearance / Startup & tray / Notifications / Terminator safety / Shortcut
  keys, all collapsed by default.
- ✅ **Loop v2** (`loop_engine.py` + `LoopPage`):
  - Drives ANY single program, not just Chrome. Default target Chrome; "Change…"
    button opens the existing ProgramPickerDialog. Reset-to-Chrome restores it.
  - Per-action **enable checkboxes** (`actions_enabled` config key) — untick to
    skip any action without losing its interval.
  - Removed the forced `SetCursorPos` to Chrome center — the loop now uses the
    cursor where the user puts it. Status text + a pro-tip explicitly instruct
    "place your cursor over the target".
  - `find_chrome()` → generic `find_target(exe, wnd_class)` (psutil proc-name +
    optional class filter + non-empty title to skip ghost windows).
  - Pro-tip in the UI: set Chrome's New Tab to a favourite URL so Open-tab
    lands there.
- ✅ **Light-theme visibility fixes** (`theme.py`): `QComboBox QAbstractItemView`
  selected-item now uses accent + accent_text (was invisible on light bg).
  `QListWidget` got its own QSS block (background + item color + hover/
  selected) — the program picker's search results were invisible in light mode.
- ✅ Sidebar footer: replaced "More info" with "Helper (AI)" (`chat` icon).
  PAGE_PARENT is now empty (no sub-pages).
- ✅ Pages registry: removed `more`, `manual`, `founder`. Added `ai`.

## v0.4 review fixes (post-sub-agent)
- 🛡 **`find_target("", "")` now returns 0**: refuses to match anything when
  both exe and class filters are empty.  Prevents a malformed saved target
  from grabbing a random visible window.
- 🛡 **`min_tabs` actually enforced**: the close-tab action refuses to close
  when `self._opened <= max(0, min_tabs - 1)`.  Floor is on tabs the loop
  opened, since we can't know the user's starting count.

## v0.4.1 — toggles, social, AI manners (Jun 8 2026)
- ✅ **CompactFlipSpin** (`clock_editor.py`): small horizontal one-column flip
  picker (number + suffix + stacked chevrons). Replaces the old QSpinBox in
  the Loop action grid.
- ✅ **ToggleSwitch instead of QCheckBox** for the per-action enable in
  LoopPage. Action row is now: [switch] [label] [compact picker].
- ✅ **Hotkey recorder coverage** expanded: Enter, /, \, ., `,`, ;, =, [, ],
  ', ~, Asterisk, NumLock, CapsLock, ScrollLock, Pause, PrintScreen, F1–F24,
  Numpad digits (`num0`..`num9`) and Numpad operators. Mirrored in
  `hotkeys._VK` so any captured combo can actually be `RegisterHotKey`'d.
- ✅ **AI manners + broader matching** (`pages.helper_answer`):
  - New `HELPER_GREETINGS` list (hello/hi/thanks/bye/who-are-you/help…).
  - Word-level tokenizer (strips punctuation, set-of-words match) with three
    score tiers: phrase 4, whole-word 2, substring 1. Greetings preferred
    when they tie or beat the KB.
- ✅ **`author.py` (new editable file)**: holds `AUTHOR` dict (name, title,
  bio, avatar icon, contact, website, social=[(label, icon, url), …]).
  AboutPage reads from it — user edits this file to change their info.
- ✅ **Social icons**: new feather-style SVGs in `icons.py` — twitter (X),
  youtube, instagram, github, linkedin, discord, mail, globe. Each entry
  with a non-empty URL in `author.social` renders as a clickable round
  button on the About page; click opens `QDesktopServices.openUrl()`
  (`mailto:` and `http(s)` both work).
- ✅ **Picker hover removed** (`theme.py`): dropped `:hover` on
  `#FlipChevron`, removed the always-on `[active="true"]` highlight on
  `#FlipSpin` (focus still gives a soft highlight when typing).

## Standing pitfall log (do NOT regress these)
1. NEVER call `super().nativeEvent(eventType, message)` — return `(False, 0)`.
2. NEVER set `_fmt`/`_ifmt` (or any field used by a Qt virtual) AFTER
   `super().__init__()` on a QSpinBox subclass — Qt's base ctor invokes
   `textFromValue()` and a Python AttributeError inside a C++-called virtual
   access-violates on PyQt6 6.11 / Python 3.14.
3. NEVER name a Qt signal `event` (shadows `QObject.event()` → hard crash).
4. NEVER call `_setup_tray()` from `MainWindow.__init__` — defer to
   `_on_first_show()` (scheduled by `main()` after `win.show()` returns).
5. NEVER add a Qt `mouseDoubleClickEvent` on TitleBar — caption double-click
   is handled natively (WM_NCLBUTTONDBLCLK); having both fires `_toggle_max`
   twice and the user sees no change.

## Phase 2.5 — final additions (Jun 8 2026)
- ✅ **Flip-style time/timer picker** (`clock_editor.py`): `FlipColumn` + `FlipTimePicker`.
  Windows-clock-style HH:MM:SS (duration) and HH:MM:AM/PM (clock) chevron picker.
  Replaces the QSpinBox/QTimeEdit on the Terminator page. Reference screenshots were
  visual-only — we did NOT copy alarm sound/snooze/repeat-days (not needed here).
  Added a `terminator.label` text field. QSS in `theme.py` (#FlipCard/#FlipNum/#FlipChevron).
- ✅ **Maximize button fix**: the max-button region returns `HTMAXBUTTON` (Win11
  snap-on-hover), which makes Windows swallow the Qt click. Fixed by handling
  `WM_NCLBUTTONUP` with `wParam==HTMAXBUTTON` in `nativeEvent` → calls `_toggle_max`.
  `_toggle_max` uses `screen().availableGeometry()` (custom maximize) so the taskbar
  stays visible on a frameless window. Restore-icon toggles on the button.

## Phase 3 — Go With Loop (Chrome) ✅ core
- `loop_engine.py`: `LoopEngine(QObject)` — finds Chrome (`Chrome_WidgetWin_1` +
  psutil proc-name check), focuses it, runs each action on its own SINGLE-SHOT
  self-rescheduling QTimer with DISTINCT intervals (never fire together).
  Actions: scroll up/down/left/right (Win32 wheel via SendInput; moves cursor to
  Chrome centre first since wheel targets the window under the cursor),
  change/open/close tab (Ctrl+Tab / Ctrl+T / Ctrl+W).
- **Safe-tabs rule:** the loop only closes tabs it OPENED itself (`_opened`
  counter) — it never closes the user's own tabs / never goes below the start count.
- Modes: manual / randomizer (jitter ±`randomizer_range`). Humanizer = Phase 4.
- LoopPage(config, app): editable interval spinboxes, Start/Stop, mode dropdown,
  scroll amount, min tabs. Wired via `app.loop_engine`. Hotkey `loop` toggles it;
  `stop_all` and quit stop it.
- Input is REAL mouse/keyboard via Win32 SendInput (offline, only psutil dep).
- ⚠️ Pitfall confirmed by review: TitleBar must NOT have a Qt `mouseDoubleClickEvent`
  — caption double-click is handled natively (WM_NCLBUTTONDBLCLK); having both
  double-toggled maximize to a no-op. `_toggle_max` clears `_custom_maxed` on the
  OS-maximize branch to avoid state desync.
- Verified: code-review sub-agent (no super().nativeEvent; AM/PM math correct;
  SendInput structs/ULONG_PTR correct; timers leak-free), headless round-trip
  smoke test, real launch survives.

## TODO / next
- Phase 4: Learning (record real rhythm) + Humanizer loop mode.
- Manual visual QA of: flip picker look in light/dark, maximize button + taskbar,
  real Chrome loop behaviour (scroll/tabs) on the user's machine.
- Phase 5: package as single .exe (PyInstaller), bundle `icon/`.

## Phase 2.5 status (Jun 2026)
- ✅ Renamed to **Automator** (`APP_NAME`, `APP_ID`, all UI).
- ✅ Random tray icon at launch from `icon/` folder.
- ✅ `terminator.fired` signal + after-action (shutdown/restart/sleep/logoff).
- ✅ `AnalogClock` + `CountdownRing` widgets in `clock_widgets.py`.
- ✅ Settings redesigned with dropdowns; full notification controls.
- ✅ Multi-monitor center-on-cursor-screen.
- ✅ Windows snap (HTMAXBUTTON + HTCAPTION via `nativeEvent`).
- ✅ `ProgramPickerDialog` (running + installed program enumeration).
- ⚙️ **Hotkey backend:** replaced `keyboard` library with Win32 `RegisterHotKey`
  (the `keyboard` C-hook crashes on Python 3.14). Dispatched via `WM_HOTKEY`
  in `nativeEvent`. HWND must be valid → registration deferred to first
  event-loop tick.
- ⚙️ **Tray + hotkey setup is deferred** to `_on_first_show()` (called via
  `QTimer.singleShot(0, ...)` from `main()`). Setting up the tray in
  `__init__` crashed `win.show()` with an access violation. Do not move it
  back into `__init__`.
- ⚙️ **`nativeEvent` guard:** the `_window_ready` flag in `MainWindow` makes
  `nativeEvent` a no-op until the first post-show tick. Keep this guard —
  without it, Windows messages arriving during initial `ShowWindow` crash
  the widget tree.
- ⚙️ `_WinMSG` ctypes struct is defined at **module level** (not inside
  `nativeEvent`) — recreating it per-message corrupted the heap.
- 🛑 **NEVER call `super().nativeEvent(eventType, message)`** from a Python
  `nativeEvent` override. On PyQt6 6.11 / Python 3.14 this access-violates
  (0xC0000005) the instant Windows posts a message during `ShowWindow` —
  this was the "closes immediately" launch crash. **Always return
  `(False, 0)`** for any message you don't handle ("not handled, let Qt do
  its default"). Confirmed by isolation test: an override that returns
  `super().nativeEvent(...)` crashes; one that returns `(False, 0)` does not.
- ⚙️ `nativeEvent` returns `(True, <hit-code>)` only for messages it handles
  (WM_HOTKEY, WM_NCHITTEST, WM_NCLBUTTONDBLCLK); everything else → `(False, 0)`.
- ⚙️ Removed `QSizeGrip` — resize is fully handled by the 8-edge WM_NCHITTEST
  logic; a QSizeGrip on a frameless window adds a native child HWND for no gain.

## Long-term Usage (operating principles for this project)
1. **Context** — update this `CLAUDE.md` before every major change; `/compact` only after.
2. **Iterative** — Plan → Build → Test → Refine, never all at once.
3. **Tools** — prefer existing skills; sub-agents for code review / heavy search; hooks for repeat chores.
4. **Communication** — concise, action-oriented.
5. **Verification** — sub-agent code review on every new module before declaring "done."
Skill: `/long-term-usage` re-applies these any time.
