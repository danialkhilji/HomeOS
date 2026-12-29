"""Shift schedule from a calendar link (ICS or webcal), such as a rota app's calendar sync link.

The link is treated as a secret: it is only read from settings, fetched on the server, and never
logged or returned by the API.
"""

from datetime import date, datetime, time, timedelta

import httpx
import icalendar
import recurring_ical_events

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.shifts.schemas import Shift, ShiftDay, ShiftScheduleResponse

logger = get_logger(__name__)

DAYS_SHOWN = 7
REFRESH_AFTER = timedelta(hours=1)
RETRY_AFTER_FAILURE = timedelta(minutes=5)
# A pull-to-refresh fetches straight away, but at most once a minute so repeated pulls
# don't hammer the calendar provider
MANUAL_REFRESH_GAP = timedelta(minutes=1)
MAX_CALENDAR_BYTES = 5 * 1024 * 1024

_calendar: icalendar.Calendar | None = None
_fetched_at: datetime | None = None
_last_attempt: datetime | None = None
_last_failed = False


def reset_cache() -> None:
    global _calendar, _fetched_at, _last_attempt, _last_failed
    _calendar = None
    _fetched_at = None
    _last_attempt = None
    _last_failed = False


def is_enabled() -> bool:
    return settings.SHIFT_CALENDAR_URL is not None


def feed_url() -> str:
    url = settings.SHIFT_CALENDAR_URL.get_secret_value().strip()
    # webcal:// only tells calendar apps to subscribe; the feed itself is served over HTTPS
    if url.lower().startswith("webcal://"):
        url = "https://" + url[len("webcal://"):]
    return url


def _describe(exc: Exception) -> str:
    # Never log the exception text: httpx errors include the full, secret URL
    if isinstance(exc, httpx.HTTPStatusError):
        return f"HTTP {exc.response.status_code}"
    return type(exc).__name__


async def _download(url: str) -> bytes:
    async with httpx.AsyncClient(
        timeout=15.0, follow_redirects=True, headers={"User-Agent": "HomeOS"}
    ) as client:
        response = await client.get(url)
        response.raise_for_status()
        if len(response.content) > MAX_CALENDAR_BYTES:
            raise ValueError("calendar is too large")
        return response.content


async def _refresh(now: datetime) -> None:
    global _calendar, _fetched_at, _last_attempt, _last_failed
    _last_attempt = now
    try:
        _calendar = icalendar.Calendar.from_ical(await _download(feed_url()))
        _fetched_at = now
        _last_failed = False
        logger.info("Shift calendar updated")
    except Exception as exc:  # noqa: BLE001 - any failure keeps the last copy; text would leak the link
        # Keep the last good copy, if there is one
        _last_failed = True
        logger.warning("Shift calendar could not be updated (%s)", _describe(exc))


def _needs_refresh(now: datetime, manual: bool = False) -> bool:
    if _last_attempt is None:
        return True
    if manual:
        wait = MANUAL_REFRESH_GAP
    else:
        wait = RETRY_AFTER_FAILURE if _last_failed else REFRESH_AFTER
    return now - _last_attempt >= wait


def _timed_shift(title: str, start: datetime, end: datetime) -> Shift:
    # A shift ending exactly at midnight still belongs to the day it started
    ends_next_day = end.date() > start.date() and end.time() != time(0)
    return Shift(
        title=title,
        start_time=f"{start:%H:%M}",
        end_time=f"{end:%H:%M}",
        ends_next_day=ends_next_day,
    )


def build_schedule(
    calendar: icalendar.Calendar, today: date, now: datetime
) -> tuple[list[ShiftDay], Shift | None]:
    """Group shifts by the local day they start, for today and the following days.

    Also returns a shift that started before today and is still running, such as a night shift.
    """
    days: dict[date, list[tuple[float, Shift]]] = {
        today + timedelta(days=offset): [] for offset in range(DAYS_SHOWN)
    }
    ongoing: Shift | None = None
    ongoing_start: datetime | None = None

    window = (today - timedelta(days=1), today + timedelta(days=DAYS_SHOWN))
    for event in recurring_ical_events.of(calendar).between(*window):
        if str(event.get("STATUS", "")).upper() == "CANCELLED":
            continue
        title = str(event.get("SUMMARY", "")).strip() or "Shift"
        start, end = event.start, event.end

        if not isinstance(start, datetime):
            # All-day entry, such as annual leave; its end date is exclusive
            day, last = start, max(end, start + timedelta(days=1))
            while day < last:
                if day in days:
                    days[day].append((float("-inf"), Shift(title=title, all_day=True)))
                day += timedelta(days=1)
            continue

        # Times with a time zone are converted to the server's; floating times are already local
        start, end = start.astimezone(), end.astimezone()
        shift = _timed_shift(title, start, end)
        if start.date() in days:
            days[start.date()].append((start.timestamp(), shift))
        elif start.date() < today and end > now and (ongoing_start is None or start > ongoing_start):
            ongoing, ongoing_start = shift, start

    schedule = [
        ShiftDay(date=day, shifts=[shift for _, shift in sorted(items, key=lambda item: item[0])])
        for day, items in days.items()
    ]
    return schedule, ongoing


async def get_schedule(refresh: bool = False) -> ShiftScheduleResponse:
    """Return the schedule, fetching the calendar again if it's due.

    `refresh` asks for a fresh copy now (pull-to-refresh), limited to once a minute.
    """
    if not is_enabled():
        return ShiftScheduleResponse(enabled=False)

    now = datetime.now().astimezone()
    if _needs_refresh(now, manual=refresh):
        await _refresh(now)

    title = settings.SHIFT_CALENDAR_TITLE.strip() or "Shifts"
    if _calendar is None:
        return ShiftScheduleResponse(enabled=True, title=title, error=True)

    days, ongoing = build_schedule(_calendar, now.date(), now)
    return ShiftScheduleResponse(
        enabled=True,
        title=title,
        days=days,
        ongoing=ongoing,
        updated_at=_fetched_at,
        stale=_last_failed,
    )
