"""Google Calendar logic for the MCP tools (primary calendar, Asia/Jerusalem).

Only three operations are implemented: list events, find free slots, create
event. events.delete / events.update exist in the API but are deliberately
NOT used anywhere in this project.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from google_auth import TIME_ZONE, calendar_service

TZ = ZoneInfo(TIME_ZONE)


def now_local() -> datetime:
    return datetime.now(TZ).replace(second=0, microsecond=0)


def _iso(dt: datetime) -> str:
    return dt.astimezone(TZ).isoformat(timespec="minutes")


def parse_datetime(value: str) -> datetime:
    """Parse ISO 8601; a time without offset is taken as Asia/Jerusalem."""
    dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=TZ)


def parse_date(value: str) -> date:
    word = value.strip().lower()
    today = now_local().date()
    if word == "today":
        return today
    if word == "tomorrow":
        return today + timedelta(days=1)
    return date.fromisoformat(word)


def _event_time(raw: dict) -> str:
    # All-day events have "date", timed events have "dateTime".
    return raw.get("dateTime") or raw.get("date", "")


def list_events(days_ahead: int = 7) -> dict:
    days_ahead = max(0, min(int(days_ahead), 60))
    now = now_local()
    end_day = now.date() + timedelta(days=days_ahead + 1)
    time_max = datetime.combine(end_day, time(0, 0), TZ)
    resp = calendar_service().events().list(
        calendarId="primary",
        timeMin=now.isoformat(),
        timeMax=time_max.isoformat(),
        singleEvents=True,
        orderBy="startTime",
        maxResults=100,
    ).execute()
    events = [
        {
            "id": e["id"],
            "title": e.get("summary", "(no title)"),
            "start": _event_time(e.get("start", {})),
            "end": _event_time(e.get("end", {})),
            "location": e.get("location", ""),
        }
        for e in resp.get("items", [])
    ]
    return {"now": _iso(now), "time_zone": TIME_ZONE, "events": events}


def find_free_slots(
    day: str, duration_minutes: int = 60, day_start: str = "09:00", day_end: str = "17:00"
) -> dict:
    target = parse_date(day)
    window_start = datetime.combine(target, time.fromisoformat(day_start), TZ)
    window_end = datetime.combine(target, time.fromisoformat(day_end), TZ)
    window_start = max(window_start, now_local())  # never suggest the past
    need = timedelta(minutes=max(5, int(duration_minutes)))

    free: list[dict] = []
    busy: list[dict] = []
    if window_start < window_end:
        resp = calendar_service().freebusy().query(
            body={
                "timeMin": window_start.isoformat(),
                "timeMax": window_end.isoformat(),
                "timeZone": TIME_ZONE,
                "items": [{"id": "primary"}],
            }
        ).execute()
        periods = resp["calendars"]["primary"].get("busy", [])
        cursor = window_start
        for period in periods:
            b_start, b_end = parse_datetime(period["start"]), parse_datetime(period["end"])
            busy.append({"start": _iso(b_start), "end": _iso(b_end)})
            if b_start - cursor >= need:
                free.append({"start": _iso(cursor), "end": _iso(b_start)})
            cursor = max(cursor, b_end)
        if window_end - cursor >= need:
            free.append({"start": _iso(cursor), "end": _iso(window_end)})

    return {
        "date": target.isoformat(),
        "now": _iso(now_local()),
        "duration_minutes": int(need.total_seconds() // 60),
        "free_windows": free,
        "busy": busy,
    }


def create_event(title: str, start: str, end: str = "", description: str = "") -> dict:
    start_dt = parse_datetime(start)
    end_dt = parse_datetime(end) if end else start_dt + timedelta(hours=1)
    if end_dt <= start_dt:
        raise ValueError("end must be after start")
    event = calendar_service().events().insert(
        calendarId="primary",
        body={
            "summary": title,
            "description": description,
            "start": {"dateTime": start_dt.isoformat(), "timeZone": TIME_ZONE},
            "end": {"dateTime": end_dt.isoformat(), "timeZone": TIME_ZONE},
        },
    ).execute()
    return {
        "status": "Event created.",
        "event_id": event["id"],
        "title": title,
        "start": _iso(start_dt),
        "end": _iso(end_dt),
        "link": event.get("htmlLink", ""),
    }
