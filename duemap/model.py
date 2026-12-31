"""Validate task fields and preserve the difference between a date and an instant."""
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import re

UTC = timezone.utc
FIELDS = ("id", "title", "category", "kind", "due", "zone", "minutes", "priority")
KINDS = {"timed", "date", "unknown"}

def zone(name):
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, TypeError) as e:
        raise ValueError(f"unknown IANA timezone: {name}") from e

def instant(value):
    try:
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError) as e:
        raise ValueError("timed deadline requires an ISO datetime with offset") from e
    if t.tzinfo is None or t.utcoffset() is None or "T" not in value:
        raise ValueError("include the offset, e.g. 2027-02-03T19:00:00+05:30")
    return t.astimezone(UTC)

def calendar_date(value):
    try:
        d = date.fromisoformat(value)
        if d.isoformat() != value:
            raise ValueError
        return d
    except (ValueError, TypeError) as e:
        raise ValueError("date must have YYYY-MM-DD format") from e

def wall(day, at, tz):
    """Find the earlier real instant of a repeated wall time; reject gaps."""
    naive = datetime.combine(day, at)
    candidates = set()
    for fold in (0, 1):
        local = naive.replace(tzinfo=tz, fold=fold)
        u = local.astimezone(UTC)
        if u.astimezone(tz).replace(tzinfo=None) == naive:
            candidates.add(u)
    if not candidates:
        raise ValueError(f"{naive} does not exist in {tz.key}")
    return min(candidates)

def integer(value, name, lo, hi):
    if isinstance(value, bool):
        raise ValueError(f"{name} must be an integer")
    try:
        n = int(value)
        if str(value).strip() != str(n):
            raise ValueError
    except (ValueError, TypeError, OverflowError) as e:
        raise ValueError(f"{name} must be an integer") from e
    if not lo <= n <= hi:
        raise ValueError(f"{name} must be {lo}–{hi}")
    return n

@dataclass(frozen=True)
class Task:
    id: str
    title: str
    category: str
    kind: str
    due: str
    zone: str
    minutes: int
    priority: int
    done: bool = False

    @classmethod
    def parse(cls, data, done=False):
        values = {k: str(data.get(k, "")).strip() for k in FIELDS}
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}", values["id"]):
            raise ValueError("id must contain 1–40 letters, digits, hyphens or underscores")
        if not 1 <= len(values["title"]) <= 120 or not 1 <= len(values["category"]) <= 50:
            raise ValueError("title and category are required (max 120/50 chars)")
        if values["kind"] not in KINDS:
            raise ValueError("kind must be timed, date or unknown")
        if values["kind"] == "timed":
            t = instant(values["due"])
            if values["zone"]:
                raise ValueError("timed tasks use an explicit offset, not zone")
            # Canonicalize equivalent instants for idempotent import.
            values["due"] = t.isoformat()
        elif values["kind"] == "date":
            d = calendar_date(values["due"])
            tz = zone(values["zone"])
            wall(d, time.min, tz)
            wall(d + timedelta(days=1), time.min, tz)
        elif values["due"] or values["zone"]:
            raise ValueError("unknown deadline must have blank due and zone")
        values["minutes"] = integer(values["minutes"], "minutes", 1, 10080)
        values["priority"] = integer(values["priority"], "priority", 1, 3)
        return cls(**values, done=bool(done))

    def fields(self):
        return {k: getattr(self, k) for k in FIELDS}

    def bounds(self):
        """Return safe planning cutoff and exclusive end of due day for date-only."""
        if self.kind == "unknown":
            return None, None
        if self.kind == "timed":
            t = instant(self.due)
            return t, t
        d = calendar_date(self.due)
        tz = zone(self.zone)
        return wall(d, time.min, tz), wall(d + timedelta(days=1), time.min, tz)

    def state(self, now):
        if self.done:
            return "done"
        if self.kind == "unknown":
            return "confirm_date"
        cutoff, end = self.bounds()
        if now >= end:
            return "overdue"
        if now >= cutoff:
            return "verify_today"
        return "upcoming"

    def due_label(self, display_zone):
        if self.kind == "unknown":
            return "Not announced"
        if self.kind == "timed":
            return instant(self.due).astimezone(display_zone).strftime("%Y-%m-%d %H:%M %Z")
        return f"{self.due} ({self.zone}); time unconfirmed"

    def edited(self, **changes):
        return Task.parse({**self.fields(), **changes}, self.done)
