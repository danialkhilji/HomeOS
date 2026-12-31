"""Shift schedule from a calendar link (ICS or webcal), such as a rota app's calendar sync link.

The link is treated as a secret: it is only read from settings, fetched on the server, and never
logged or returned by the API.
"""

import asyncio
import re
from collections.abc import Iterator
from datetime import date, datetime, time, timedelta

import httpx
import icalendar
import recurring_ical_events

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.shifts.schemas import (
    Shift,
    ShiftDay,
    ShiftKind,
    ShiftRotaResponse,
    ShiftScheduleResponse,
)

logger = get_logger(__name__)

DAYS_SHOWN = 7
# The full rota covers this month up to the end of the published rota, capped so a calendar
# with endlessly repeating events still has an end
ROTA_MAX_DAYS = 366
REFRESH_AFTER = timedelta(hours=1)
RETRY_AFTER_FAILURE = timedelta(minutes=5)
# A pull-to-refresh fetches straight away, but at most once a minute so repeated pulls
# don't hammer the calendar provider
MANUAL_REFRESH_GAP = timedelta(minutes=1)
MAX_CALENDAR_BYTES = 5 * 1024 * 1024

# Shift kinds from words in the shift name, checked in this order. Rota apps name shifts
# differently, so anything unrecognised is "other".
KIND_KEYWORDS: list[tuple[ShiftKind, tuple[str, ...]]] = [
    ("leave", ("leave", "holiday", "vacation")),
    ("night", ("night",)),
    ("early", ("early", "morning")),
    ("late", ("late", "twilight", "evening")),
    ("day", ("mid", "day", "long")),
]
LEAVE_CODES = {"al", "a/l"}
FILLER_WORDS = {"shift", "duty"}

_calendar: icalendar.Calendar | None = None
_fetched_at: datetime | None = None
_last_attempt: datetime | None = None
_last_failed = False
# One download at a time, so requests that arrive during the first one wait for it
_refresh_lock = asyncio.Lock()


def reset_cache() -> None:
    global _calendar, _fetched_at, _last_attempt, _last_failed, _refresh_lock
    _calendar = None
    _fetched_at = None
    _last_attempt = None
    _last_failed = False
    _refresh_lock = asyncio.Lock()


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


async def _load_calendar(now: datetime, refresh: bool = False) -> icalendar.Calendar | None:
    # Without a copy yet, wait for a download that is already running instead of showing an error
    if _needs_refresh(now, manual=refresh) or (_calendar is None and _refresh_lock.locked()):
        async with _refresh_lock:
            # Another request may have finished a download while this one waited
            if _needs_refresh(now, manual=refresh):
                await _refresh(now)
    return _calendar


def _title() -> str:
    return settings.SHIFT_CALENDAR_TITLE.strip() or "Shifts"


# --- Describing shifts ---


def shift_kind(title: str, ends_next_day: bool = False) -> ShiftKind:
    name = title.lower()
    if name.strip() in LEAVE_CODES:
        return "leave"
    for kind, keywords in KIND_KEYWORDS:
        if any(keyword in name for keyword in keywords):
            return kind
    # An unnamed shift that runs past midnight is a night shift
    return "night" if ends_next_day else "other"


def short_label(title: str) -> str:
    """A label of up to 4 characters for chips, e.g. "Late 1 shift" -> "L1", "SPA 2 shift" -> "SPA2"."""
    parts = []
    for word in title.split():
        if word.lower() in FILLER_WORDS:
            continue
        if word.isdigit() or (word.isupper() and len(word) <= 4):
            parts.append(word)  # numbers and codes such as SPA or AL stay whole
            continue
        prefix = re.match(r"[^A-Za-z0-9]*", word).group(0)  # keep symbols such as £
        rest = word[len(prefix):]
        parts.append(prefix + rest[:1].upper())
    return "".join(parts)[:4] or title.strip()[:3]


def _make_shift(title: str, start: datetime | None = None, end: datetime | None = None) -> Shift:
    if start is None or end is None:
        return Shift(title=title, all_day=True, kind=shift_kind(title), short=short_label(title))
    # A shift ending exactly at midnight still belongs to the day it started
    ends_next_day = end.date() > start.date() and end.time() != time(0)
    return Shift(
        title=title,
        start_time=f"{start:%H:%M}",
        end_time=f"{end:%H:%M}",
        ends_next_day=ends_next_day,
        kind=shift_kind(title, ends_next_day),
        short=short_label(title),
    )


def _shifts_between(
    calendar: icalendar.Calendar, first: date, last: date
) -> Iterator[tuple[date, float, Shift, datetime | None, datetime | None]]:
    """Yield (day, sort key, shift, local start, local end) for shifts between two dates.

    Timed shifts belong to the local day they start. All-day entries, such as annual leave,
    appear on every day they cover; their start and end are None.
    """
    # A broken repeating series is skipped rather than hiding the whole rota
    for event in recurring_ical_events.of(calendar, skip_bad_series=True).between(first, last):
        if str(event.get("STATUS", "")).upper() == "CANCELLED":
            continue
        title = str(event.get("SUMMARY", "")).strip() or "Shift"
        start, end = event.start, event.end

        if not isinstance(start, datetime):
            # All-day entry; its end date is exclusive. Only the days asked for are listed, so a
            # long entry such as a year of leave doesn't run past the end of the rota.
            day = max(start, first)
            stop = min(max(end, start + timedelta(days=1)), last)
            while day < stop:
                yield day, float("-inf"), _make_shift(title), None, None
                day += timedelta(days=1)
            continue

        # Times with a time zone are converted to the server's; floating times are already local
        start, end = start.astimezone(), end.astimezone()
        yield start.date(), start.timestamp(), _make_shift(title, start, end), start, end


def _group(entries: list[tuple[date, float, Shift]]) -> dict[date, list[Shift]]:
    grouped: dict[date, list[tuple[float, Shift]]] = {}
    for day, key, shift in entries:
        grouped.setdefault(day, []).append((key, shift))
    return {
        day: [shift for _, shift in sorted(items, key=lambda item: item[0])]
        for day, items in grouped.items()
    }


# --- This week ---


def build_schedule(
    calendar: icalendar.Calendar, today: date, now: datetime
) -> tuple[list[ShiftDay], Shift | None]:
    """Group shifts by the local day they start, for today and the following days.

    Also returns a shift that started before today and is still running, such as a night shift.
    """
    week = [today + timedelta(days=offset) for offset in range(DAYS_SHOWN)]
    entries = []
    ongoing: Shift | None = None
    ongoing_start: datetime | None = None

    for day, key, shift, start, end in _shifts_between(
        calendar, today - timedelta(days=1), today + timedelta(days=DAYS_SHOWN)
    ):
        if today <= day < today + timedelta(days=DAYS_SHOWN):
            entries.append((day, key, shift))
        elif start is not None and day < today and end > now and (
            ongoing_start is None or start > ongoing_start
        ):
            ongoing, ongoing_start = shift, start

    grouped = _group(entries)
    return [ShiftDay(date=day, shifts=grouped.get(day, [])) for day in week], ongoing


# --- Full rota ---


def _weekend_off(saturday: date, grouped: dict[date, list[Shift]]) -> bool:
    if grouped.get(saturday) or grouped.get(saturday + timedelta(days=1)):
        return False
    # A Friday night shift runs into Saturday morning
    friday = saturday - timedelta(days=1)
    return not any(shift.ends_next_day for shift in grouped.get(friday, []))


def build_rota(calendar: icalendar.Calendar, today: date) -> ShiftRotaResponse:
    """Every shift from the start of this month to the end of the published rota."""
    first = today.replace(day=1)
    entries = [
        (day, key, shift)
        for day, key, shift, _, _ in _shifts_between(
            calendar, first, first + timedelta(days=ROTA_MAX_DAYS)
        )
        if day >= first
    ]
    grouped = _group(entries)
    if not grouped:
        return ShiftRotaResponse(enabled=True, title=_title(), start=first)
    end = max(grouped)

    # Only weekends inside the published rota count, since later ones aren't known yet
    next_weekend_off = None
    saturday = today + timedelta(days=(5 - today.weekday()) % 7)
    while saturday + timedelta(days=1) <= end:
        if _weekend_off(saturday, grouped):
            next_weekend_off = saturday
            break
        saturday += timedelta(days=7)

    next_leave = next(
        (
            day
            for day in sorted(grouped)
            if day >= today and any(shift.kind == "leave" for shift in grouped[day])
        ),
        None,
    )

    return ShiftRotaResponse(
        enabled=True,
        title=_title(),
        start=first,
        end=end,
        days=[ShiftDay(date=day, shifts=grouped[day]) for day in sorted(grouped)],
        next_weekend_off=next_weekend_off,
        next_leave=next_leave,
    )


# --- Endpoints ---


async def get_schedule(refresh: bool = False) -> ShiftScheduleResponse:
    """Return this week's schedule, fetching the calendar again if it's due.

    `refresh` asks for a fresh copy now (pull-to-refresh), limited to once a minute.
    """
    if not is_enabled():
        return ShiftScheduleResponse(enabled=False)

    now = datetime.now().astimezone()
    calendar = await _load_calendar(now, refresh)
    if calendar is None:
        return ShiftScheduleResponse(enabled=True, title=_title(), error=True)

    try:
        days, ongoing = build_schedule(calendar, now.date(), now)
    except Exception as exc:  # noqa: BLE001 - a malformed calendar shows an error, not a crash
        logger.warning("Shift calendar could not be read (%s)", type(exc).__name__)
        return ShiftScheduleResponse(enabled=True, title=_title(), error=True)
    return ShiftScheduleResponse(
        enabled=True,
        title=_title(),
        days=days,
        ongoing=ongoing,
        updated_at=_fetched_at,
        stale=_last_failed,
    )


async def get_rota() -> ShiftRotaResponse:
    if not is_enabled():
        return ShiftRotaResponse(enabled=False)

    now = datetime.now().astimezone()
    calendar = await _load_calendar(now)
    if calendar is None:
        return ShiftRotaResponse(enabled=True, title=_title(), error=True)

    try:
        rota = build_rota(calendar, now.date())
    except Exception as exc:  # noqa: BLE001 - a malformed calendar shows an error, not a crash
        logger.warning("Shift calendar could not be read (%s)", type(exc).__name__)
        return ShiftRotaResponse(enabled=True, title=_title(), error=True)
    rota.updated_at = _fetched_at
    rota.stale = _last_failed
    return rota
