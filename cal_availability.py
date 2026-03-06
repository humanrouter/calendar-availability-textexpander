#!/usr/bin/env python3
"""
cal_availability.py — outputs free slots for next week within working hours
Usage: python3 cal_availability.py
TextExpander shell snippet:
    #!/bin/zsh
    /opt/homebrew/bin/python3 "/path/to/cal_availability.py"
"""

import datetime
import os
import sys
from zoneinfo import ZoneInfo

# ── Config ────────────────────────────────────────────────────────────────────
TIMEZONE        = ZoneInfo("America/Chicago")   # change to your timezone
WORK_START      = datetime.time(11, 30)          # earliest slot shown
WORK_END        = datetime.time(16, 30)          # latest slot shown
MIN_BLOCK_MINS  = 30                              # minimum free block to show
BUFFER_MINS     = 15                              # buffer added before/after each event
CREDENTIALS_FILE = os.path.expanduser("~/availability_credentials.json")
TOKEN_FILE       = os.path.expanduser("~/availability_token.json")
# ─────────────────────────────────────────────────────────────────────────────

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]


def get_service():
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build

    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    return build("calendar", "v3", credentials=creds)


def next_week_range():
    """Returns (monday, saturday) as date objects for next Mon–Fri."""
    today = datetime.date.today()
    days_until_monday = (7 - today.weekday()) % 7 or 7
    monday = today + datetime.timedelta(days=days_until_monday)
    saturday = monday + datetime.timedelta(days=5)
    return monday, saturday


def fetch_busy_times(service, start_date, end_date):
    """Fetch busy intervals across all readable calendars."""
    tz_str = str(TIMEZONE)
    time_min = datetime.datetime.combine(start_date, datetime.time.min, tzinfo=TIMEZONE).isoformat()
    time_max = datetime.datetime.combine(end_date, datetime.time.min, tzinfo=TIMEZONE).isoformat()

    calendars_result = service.calendarList().list().execute()
    calendar_ids = [
        cal["id"] for cal in calendars_result.get("items", [])
        if cal.get("accessRole") in ("owner", "writer", "reader")
    ]

    items = [{"id": cal_id} for cal_id in calendar_ids]
    body = {
        "timeMin": time_min,
        "timeMax": time_max,
        "timeZone": tz_str,
        "items": items,
    }

    freebusy = service.freebusy().query(body=body).execute()
    busy_intervals = []
    for cal_id in calendar_ids:
        cal_busy = freebusy.get("calendars", {}).get(cal_id, {}).get("busy", [])
        for interval in cal_busy:
            s = datetime.datetime.fromisoformat(interval["start"]).astimezone(TIMEZONE)
            e = datetime.datetime.fromisoformat(interval["end"]).astimezone(TIMEZONE)
            s -= datetime.timedelta(minutes=BUFFER_MINS)
            e += datetime.timedelta(minutes=BUFFER_MINS)
            busy_intervals.append((s, e))

    return busy_intervals


def merge_intervals(intervals):
    """Merge overlapping intervals."""
    if not intervals:
        return []
    sorted_intervals = sorted(intervals, key=lambda x: x[0])
    merged = [sorted_intervals[0]]
    for start, end in sorted_intervals[1:]:
        if start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def free_slots_for_day(date, busy_intervals):
    """Return list of (start, end) free datetime slots for a given date."""
    day_start = datetime.datetime.combine(date, WORK_START, tzinfo=TIMEZONE)
    day_end   = datetime.datetime.combine(date, WORK_END,   tzinfo=TIMEZONE)

    day_busy = []
    for s, e in busy_intervals:
        if e > day_start and s < day_end:
            day_busy.append((max(s, day_start), min(e, day_end)))

    day_busy = merge_intervals(day_busy)

    free = []
    cursor = day_start
    for busy_start, busy_end in day_busy:
        if busy_start > cursor:
            free.append((cursor, busy_start))
        cursor = max(cursor, busy_end)
    if cursor < day_end:
        free.append((cursor, day_end))

    min_delta = datetime.timedelta(minutes=MIN_BLOCK_MINS)
    return [(s, e) for s, e in free if (e - s) >= min_delta]


def fmt_time(dt):
    """Format like '11:30am' or '2pm'."""
    t = dt.strftime("%I:%M%p").lstrip("0").lower()
    t = t.replace(":00", "")
    return t


def fmt_slot(s, e):
    return f"{fmt_time(s)}–{fmt_time(e)}"


def build_availability_text(free_by_day):
    lines = ["Here's my availability next week (all times CT):\n"]
    any_avail = False

    for date, slots in free_by_day:
        day_label = date.strftime("%A %-m/%-d")
        if not slots:
            lines.append(f"• {day_label}: Fully booked")
        else:
            slot_strs = ", ".join(fmt_slot(s, e) for s, e in slots)
            lines.append(f"• {day_label}: {slot_strs}")
            any_avail = True

    if not any_avail:
        lines.append("\n(Fully booked next week — happy to look at the following week!)")
    else:
        lines.append("\nLet me know what works for you!")

    return "\n".join(lines)


def main():
    try:
        service = get_service()
    except Exception as e:
        print(f"[Calendar auth error: {e}]", file=sys.stderr)
        sys.exit(1)

    monday, saturday = next_week_range()
    busy = fetch_busy_times(service, monday, saturday)
    busy = merge_intervals(busy)

    weekdays = [monday + datetime.timedelta(days=i) for i in range(5)]
    free_by_day = [(day, free_slots_for_day(day, busy)) for day in weekdays]

    print(build_availability_text(free_by_day))


if __name__ == "__main__":
    main()
