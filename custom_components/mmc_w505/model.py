"""Session/replay logic independent of Home Assistant for offline tests."""
from dataclasses import dataclass, asdict

from .const import ACTIVE_STATES, STATUS_NAMES
from .parser import Advertisement, Frame


@dataclass
class Results:
    session_start: float | None = None
    fast: float | None = None
    fast_time: float | None = None
    full: float | None = None
    full_time: float | None = None

    @property
    def latest(self):
        return self.full if self.full_time is not None else self.fast

    @property
    def timestamp(self):
        return self.full_time if self.full_time is not None else self.fast_time

    @property
    def kind(self):
        return "full" if self.full_time is not None else "fast" if self.fast_time is not None else None


class Measurement:
    def __init__(self, restored: dict | None = None):
        self.results = Results(**{k: v for k, v in (restored or {}).items() if k in Results.__dataclass_fields__})
        self.start: float | None = None
        self.active = False
        self.completed = False
        self.gatt_seen = False
        self.status = "idle"
        self.live = None
        self.displayed = None
        self.elapsed = None
        self.remaining = None
        self.progress = None

    def snapshot(self):
        return asdict(self.results)

    def fresh(self, now):
        stamp = self.results.timestamp
        return stamp is not None and 0 <= now - stamp < 86400

    def _begin(self, start):
        self.start = start
        self.active = True
        self.completed = False
        self.gatt_seen = False
        self.status = "starting"
        self.live = self.displayed = self.elapsed = self.remaining = self.progress = None

    def _same_result_session(self):
        return (self.start is not None and self.results.session_start is not None
                and abs(self.start - self.results.session_start) <= 12)

    def _save(self, kind, value, now):
        if value is None or self.start is None:
            return False
        if not self._same_result_session():
            self.results = Results(session_start=self.start)
        if kind == "fast" and self.results.fast_time is None and self.results.full_time is None:
            self.results.fast, self.results.fast_time = value, now
            return True
        if kind == "full" and self.results.full_time is None:
            self.results.full, self.results.full_time = value, now
            return True
        return False

    def advertisement(self, ad: Advertisement, now, connected=False):
        # A new start is required before accepting passive-only results.
        # A broad/replayed final advertisement alone is never a new measurement.
        if ad.status in (1, 2):
            if not self.active:
                self._begin(now)
            if not self.gatt_seen:
                self.status = STATUS_NAMES[ad.status]
        if not self.active or connected:
            return False
        if ad.status == 7:
            self.status = "fast_ready"
            return self._save("fast", ad.temperature, now)
        if ad.status == 5 and not self.gatt_seen:
            self.status = "full_measuring"
        if ad.status == 8 and ad.temperature is not None:
            changed = self._save("full", ad.temperature, now)
            self.active, self.completed, self.status = False, True, "completed"
            self.progress, self.remaining = 100, 0
            return changed
        return False

    def frame(self, frame: Frame, now):
        inferred_start = now - frame.elapsed
        # A GATT stream can be rejoined after disconnect or HA restart.
        # Elapsed time identifies the same measurement despite packet retries.
        if self.active and not self.gatt_seen:
            previous_start = self.start
            # Refine the estimate from a passive start after a late connection.
            if previous_start is not None and self._same_result_session():
                self.results.session_start = inferred_start
            self.start = inferred_start
        elif self.start is None or abs(self.start - inferred_start) > 12:
            self._begin(inferred_start)
        # Repeated final frames must never refresh result time.
        self.gatt_seen = True
        self.live, self.displayed, self.elapsed = frame.live, frame.displayed, frame.elapsed
        self.status = STATUS_NAMES[frame.status]
        self.active = frame.status in ACTIVE_STATES
        self.completed = frame.status == 8
        self.progress = 100 if self.completed else min(99, round(frame.elapsed * 100 / 305))
        if frame.status == 8:
            self.remaining = 0
        elif frame.status in (5, 6):
            self.remaining = frame.remaining + (5 if frame.status == 5 else 0)
        else:
            self.remaining = max(0, 305 - frame.elapsed)
        if frame.status == 7:
            return self._save("fast", frame.displayed, now)
        if frame.status == 8:
            return self._save("full", frame.displayed, now)
        return False

    def interrupt(self):
        if self.active:
            self.active = False
            self.status = "connection_lost"
        self.live = self.displayed = self.elapsed = self.remaining = self.progress = None
