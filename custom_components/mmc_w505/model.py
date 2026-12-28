"""Session/replay logic independent of Home Assistant for offline tests."""
from dataclasses import dataclass, asdict

from .const import (
    ACTIVE_STATES, PROFILES, RESULT_FRESH_SECONDS, RESULT_RECENT_SECONDS,
    STATUS_NAMES,
)
from .parser import Advertisement, Frame


@dataclass
class Results:
    session_start: float | None = None
    fast: float | None = None
    fast_time: float | None = None
    full: float | None = None
    full_time: float | None = None
    fast_profile: int | None = None
    full_profile: int | None = None

    @classmethod
    def restore(cls, data):
        if not isinstance(data, dict):
            return cls()
        result = cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        for field in ("fast_profile", "full_profile"):
            if getattr(result, field) not in PROFILES:
                setattr(result, field, None)
        return result

    @property
    def latest(self):
        return self.full if self.full_time is not None else self.fast

    @property
    def timestamp(self):
        return self.full_time if self.full_time is not None else self.fast_time

    @property
    def kind(self):
        return "full" if self.full_time is not None else "fast" if self.fast_time is not None else None

    @property
    def profile(self):
        return self.full_profile if self.full_time is not None else self.fast_profile

    def within(self, now, seconds):
        return self.timestamp is not None and 0 <= now - self.timestamp < seconds


class Measurement:
    def __init__(self, restored: dict | None = None):
        data = restored if isinstance(restored, dict) else {}
        # Keep the v0.1.2 top-level store layout. Old results have no known profile.
        self.results = Results.restore(data)
        saved_profiles = data.get("profiles")
        if not isinstance(saved_profiles, dict):
            saved_profiles = {}
        self.profiles = {p: Results.restore(saved_profiles.get(str(p))) for p in PROFILES}
        self.start: float | None = None
        self.active = False
        self.completed = False
        self.gatt_seen = False
        self.profile: int | None = None
        self.status = "idle"
        self.live = None
        self.displayed = None
        self.elapsed = None
        self.remaining = None
        self.progress = None

    def result_for(self, profile=None):
        return self.results if profile is None else self.profiles[profile]

    def snapshot(self):
        return {
            **asdict(self.results),
            "profiles": {str(p): asdict(r) for p, r in self.profiles.items()},
        }

    def fresh(self, now, profile=None):
        return self.result_for(profile).within(now, RESULT_FRESH_SECONDS)

    def recent(self, now, profile=None):
        return self.result_for(profile).within(now, RESULT_RECENT_SECONDS)

    def _begin(self, start):
        self.start = start
        self.active = True
        self.completed = False
        self.gatt_seen = False
        self.profile = None
        self.status = "starting"
        self.live = self.displayed = self.elapsed = self.remaining = self.progress = None

    def _same_result_session(self, result=None):
        r = self.results if result is None else result
        return (self.start is not None and r.session_start is not None
                and abs(self.start - r.session_start) <= 12)

    def _record_profile(self, kind, profile, value, stamp):
        """Store only explicitly identified results; never move older data between profiles."""
        if profile not in PROFILES:
            return False
        r = self.profiles[profile]
        if not self._same_result_session(r):
            if r.timestamp is not None and r.timestamp >= stamp:
                return False
            r = self.profiles[profile] = Results(session_start=self.start)
        if kind == "fast" and r.full_time is not None:
            return False
        if getattr(r, f"{kind}_time") is not None:
            return False
        setattr(r, kind, value)
        setattr(r, f"{kind}_time", stamp)
        setattr(r, f"{kind}_profile", profile)
        return True

    def _save(self, kind, value, now, profile=None):
        if value is None or self.start is None:
            return False
        profile = profile if profile in PROFILES else None
        if not self._same_result_session():
            self.results = Results(session_start=self.start)
        r = self.results
        if kind == "fast" and r.full_time is not None:
            return False
        stamp = getattr(r, f"{kind}_time")
        previous_profile = getattr(r, f"{kind}_profile")
        changed = False
        if stamp is None:
            # A user change mid-session must not show the other user's quick result.
            # The earlier user's independent result remains stored.
            if (kind == "full" and profile is not None and
                    r.fast_profile is not None and r.fast_profile != profile):
                r.fast = r.fast_time = r.fast_profile = None
            setattr(r, kind, value)
            setattr(r, f"{kind}_time", now)
            setattr(r, f"{kind}_profile", profile)
            stamp = now
            changed = True
        elif (previous_profile is None and profile is not None
              and getattr(r, kind) == value):
            # A passive-only result can be identified later by a matching GATT
            # result of this same session, without refreshing its timestamp.
            if (kind == "full" and r.fast_profile is not None
                    and r.fast_profile != profile):
                r.fast = r.fast_time = r.fast_profile = None
            setattr(r, f"{kind}_profile", profile)
            changed = True
        else:
            # A retransmission must never refresh time or transfer ownership.
            return False
        if profile is not None:
            changed = self._record_profile(kind, profile, value, stamp) or changed
        return changed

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
        # Advertisements have no verified user identifier. Save the general
        # result only; a matching result frame may identify it later.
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
            if previous_start is not None and self._same_result_session():
                for r in (self.results, *self.profiles.values()):
                    if self._same_result_session(r):
                        r.session_start = inferred_start
            self.start = inferred_start
        elif self.start is None or abs(self.start - inferred_start) > 12:
            self._begin(inferred_start)
        self.gatt_seen = True
        self.profile = frame.profile if frame.profile in PROFILES else None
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
            return self._save("fast", frame.displayed, now, self.profile)
        if frame.status == 8:
            return self._save("full", frame.displayed, now, self.profile)
        return False

    def interrupt(self):
        if self.active:
            self.active = False
            self.status = "connection_lost"
        # Leaving the session invalidates passive attribution until GATT returns.
        self.profile = None
        self.live = self.displayed = self.elapsed = self.remaining = self.progress = None
