"""
Terminator engine.

Arm -> wait until the set time (countdown or clock) -> send a soft close to the
target(s) -> wait the soft-close grace period (with an optional warning) ->
force-close anything still running.

Built on QTimers so everything runs on the GUI thread; no extra threads.
"""

from datetime import datetime, timedelta

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from . import procutil


def fmt_duration(seconds: int) -> str:
    seconds = max(0, int(seconds))
    h, m, s = seconds // 3600, (seconds % 3600) // 60, seconds % 60
    if h:
        return f"{h}h {m:02d}m"
    if m:
        return f"{m}m {s:02d}s"
    return f"{s}s"


class Terminator(QObject):
    armed_changed = pyqtSignal(bool)
    tick = pyqtSignal(int)          # seconds remaining until fire
    message = pyqtSignal(str)       # human-readable status messages
    fired = pyqtSignal()            # emitted when the force-phase completes
    # NOTE: never name a QObject signal "event" - it shadows QObject.event().

    def __init__(self, config):
        super().__init__()
        self.config = config
        self.armed = False
        self.fire_at = None

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._on_tick)

        self._wait_timer = QTimer(self)
        self._wait_timer.setSingleShot(True)
        self._wait_timer.timeout.connect(self._force_phase)

        self._warn_timer = QTimer(self)
        self._warn_timer.setSingleShot(True)
        self._warn_timer.timeout.connect(self._warn)

    # ------------------------------------------------------------------ arm
    def toggle(self):
        self.disarm("Terminator disarmed.") if self.armed else self.arm()

    def arm(self):
        targets = self.config.get("terminator", "targets", default=[])
        if not targets:
            self.message.emit("No target set - open Terminator and add an .exe first.")
            return
        delay = self._compute_delay()
        if not delay or delay <= 0:
            self.message.emit("Set a valid time first.")
            return
        self.fire_at = datetime.now() + timedelta(seconds=delay)
        self.armed = True
        self._timer.start()
        self.armed_changed.emit(True)
        self.tick.emit(delay)
        self.message.emit(f"Terminator armed - fires in {fmt_duration(delay)}.")

    def disarm(self, msg="Terminator disarmed."):
        was = self.armed
        self.armed = False
        self.fire_at = None
        self._timer.stop()
        self._wait_timer.stop()
        self._warn_timer.stop()
        if was:
            self.armed_changed.emit(False)
        if msg:
            self.message.emit(msg)

    # ------------------------------------------------------------------ timing
    def _compute_delay(self):
        mode = self.config.get("terminator", "mode", default="countdown")
        if mode == "countdown":
            return int(self.config.get("terminator", "countdown_seconds", default=2700))
        hhmm = self.config.get("terminator", "clock_time", default="23:00")
        try:
            hh, mm = (int(x) for x in hhmm.split(":"))
        except Exception:
            return None
        now = datetime.now()
        target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if target <= now:
            target += timedelta(days=1)
        return int((target - now).total_seconds())

    def remaining(self) -> int:
        if not self.fire_at:
            return 0
        return max(0, int((self.fire_at - datetime.now()).total_seconds()))

    def _on_tick(self):
        rem = self.remaining()
        self.tick.emit(rem)
        if rem <= 0:
            self._timer.stop()
            self._fire()

    # ------------------------------------------------------------------ fire
    def _targets_and_protected(self):
        return (self.config.get("terminator", "targets", default=[]),
                self.config.get("terminator", "protected", default=[]))

    def _fire(self):
        targets, protected = self._targets_and_protected()
        wait = int(self.config.get("terminator", "soft_close_wait", default=90))
        procs = procutil.find_target_processes(targets)
        closed = 0
        for p in procs:
            try:
                name = p.name()
            except Exception:
                name = "?"
            if procutil.is_protected(name, protected):
                continue
            procutil.soft_close(p)
            closed += 1
        if closed:
            self.message.emit(f"Soft-close sent to {closed} program(s). "
                            f"Force-close in {fmt_duration(wait)}.")
        else:
            self.message.emit("Target not running - will re-check before force-close.")

        if (self.config.get("behavior", "warn_before_kill", default=True)):
            warn_s = int(self.config.get("behavior", "warn_seconds", default=60))
            if wait > warn_s:
                self._warn_timer.start((wait - warn_s) * 1000)
        self._wait_timer.start(max(1, wait) * 1000)

    def _warn(self):
        self.message.emit("Force-closing the target shortly...")

    def _force_phase(self):
        targets, protected = self._targets_and_protected()
        killed = 0
        for p in procutil.find_target_processes(targets):
            try:
                name = p.name()
            except Exception:
                name = "?"
            if procutil.is_protected(name, protected):
                self.message.emit(f"Skipped protected program: {name}")
                continue
            if procutil.is_alive(p):
                procutil.force_kill(p)
                killed += 1
        self.message.emit(f"Force-closed {killed} program(s)." if killed
                        else "Nothing left to force-close.")
        self.fired.emit()
        self.disarm(msg=None)
