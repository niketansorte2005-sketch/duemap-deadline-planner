"""Allocate work in user-defined daily windows without inventing missing cutoffs."""
from dataclasses import dataclass
from datetime import datetime, timedelta, time
from .model import UTC, wall, zone, integer

@dataclass(frozen=True)
class Session:
    day: str
    start: datetime
    end: datetime
    task_id: str
    title: str
    minutes: int

@dataclass
class Plan:
    now: datetime
    timezone: str
    days: int
    slots: list
    sessions: list
    tasks: list
    warnings: list

    def as_dict(self):
        tz = zone(self.timezone)
        def local(dt):
            return dt.astimezone(tz).isoformat()
        return {"as_of":local(self.now),"timezone":self.timezone,"days":self.days,
                "slots":self.slots, "sessions":[{"day":s.day,"start":local(s.start), "end":local(s.end),
                    "task_id":s.task_id,"title":s.title,"minutes":s.minutes} for s in self.sessions],
                "tasks":self.tasks, "warnings":self.warnings,
                "totals":{"planned_minutes":sum(s.minutes for s in self.sessions),
                  "available_minutes":sum(s["available"] for s in self.slots),
                  "at_risk":sum(r["classification"]=="capacity_risk" for r in self.tasks),
                  "verify":sum(r["classification"] in ("verify_today","confirm_date") for r in self.tasks),
                  "overdue":sum(r["classification"]=="overdue" for r in self.tasks)}}

def work_plan(tasks, now, timezone="Asia/Kolkata", days=7, start="18:00",
              minutes=120, skip_weekends=False):
    tz = zone(timezone)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    now = now.astimezone(UTC)
    days = integer(days,"days",1,31)
    minutes = integer(minutes,"daily minutes",1,720)
    try:
        start_time = time.fromisoformat(start)
        if len(start) != 5 or start_time.second or start_time.tzinfo:
            raise ValueError
    except (ValueError, TypeError) as e:
        raise ValueError("session start must be HH:MM") from e
    if start_time.hour*60 + start_time.minute + minutes > 1440:
        raise ValueError("daily session must not extend past local midnight")
    first = now.astimezone(tz).date()
    # Work windows are UTC instants; truncate today to the present and local day boundary.
    windows, slots, warnings = [], [], []
    for i in range(days):
        day = first + timedelta(days=i)
        label = day.isoformat()
        if skip_weekends and day.weekday() >= 5:
            slots.append({"day":label,"available":0,"planned":0})
            continue
        try:
            begin = wall(day,start_time,tz)
            midnight = wall(day+timedelta(days=1),time.min,tz)
        except ValueError as exc:
            warnings.append(f"Skipped {label}: {exc}")
            slots.append({"day":label,"available":0,"planned":0})
            continue
        end = min(begin+timedelta(minutes=minutes),midnight)
        cursor = min(max(now,begin),end)
        available = max(0,int((end-cursor).total_seconds()//60))
        slots.append({"day":label,"available":available,"planned":0})
        windows.append([cursor,end,slots[-1]])
    horizon = wall(first+timedelta(days=days),time.min,tz)
    tasks = list(tasks)
    if len({t.id for t in tasks}) != len(tasks):
        raise ValueError("duplicate task IDs")
    upcoming = [t for t in tasks if t.state(now) == "upcoming"]
    upcoming.sort(key=lambda t:(t.bounds()[0],t.priority,t.id))
    sessions, allocations = [], {}
    for task in upcoming:
        remaining = task.minutes
        cutoff,_ = task.bounds()
        for window in windows:
            cursor,end,slot = window
            stop = min(end,cutoff)
            free = max(0,int((stop-cursor).total_seconds()//60))
            take = min(remaining,free)
            if not take:
                continue
            new_end = cursor+timedelta(minutes=take)
            sessions.append(Session(slot["day"],cursor,new_end,task.id,task.title,take))
            slot["planned"] += take
            window[0] = new_end
            remaining -= take
            if remaining == 0:
                break
        allocations[task.id] = task.minutes-remaining
    records = []
    for task in sorted(tasks,key=lambda t:(t.state(now)=="done",t.bounds()[0] or datetime.max.replace(tzinfo=UTC),t.priority,t.id)):
        state = task.state(now)
        assigned = allocations.get(task.id,0)
        remaining = 0 if state == "done" else task.minutes-assigned
        cutoff,_ = task.bounds()
        if state == "upcoming":
            if remaining == 0:
                state = "scheduled"
            elif cutoff <= horizon:
                state = "capacity_risk"
            else:
                state = "beyond_horizon"
        records.append({"id":task.id,"title":task.title,"category":task.category,
                        "kind":task.kind,"deadline":task.due_label(tz),"priority":task.priority,
                        "estimate":task.minutes,"planned":assigned,"remaining":remaining,
                        "classification":state})
    sessions.sort(key=lambda s:s.start)
    return Plan(now,timezone,days,slots,sessions,records,warnings)
