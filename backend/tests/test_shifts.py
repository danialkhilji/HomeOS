import asyncio
import logging
import time
from datetime import date, datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import httpx
import icalendar
import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr

from app.core.config import Settings, settings
from app.core.logging import setup_logging
from app.main import app
from app.modules.shifts import service

LONDON = ZoneInfo("Europe/London")
TODAY = date(2026, 12, 29)
SECRET = "secret-token-123"
LINK = f"https://rota.example/{SECRET}/calendar.ics"


@pytest.fixture(autouse=True)
def london_time(monkeypatch):
    # Local times in these tests assume the server runs in London, like the default install
    monkeypatch.setenv("TZ", "Europe/London")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


@pytest.fixture(autouse=True)
def fresh_cache():
    service.reset_cache()
    yield
    service.reset_cache()


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


def _stamp(value: datetime) -> str:
    return value.strftime("%Y%m%dT%H%M%S")


def timed(summary: str, start: datetime, end: datetime, *extra: str) -> str:
    return "\r\n".join([
        "BEGIN:VEVENT",
        f"UID:{uuid4()}",
        "DTSTAMP:20261201T000000Z",
        f"SUMMARY:{summary}",
        f"DTSTART;TZID=Europe/London:{_stamp(start)}",
        f"DTEND;TZID=Europe/London:{_stamp(end)}",
        *extra,
        "END:VEVENT",
    ])


def all_day(summary: str, start: date, end: date) -> str:
    return "\r\n".join([
        "BEGIN:VEVENT",
        f"UID:{uuid4()}",
        "DTSTAMP:20261201T000000Z",
        f"SUMMARY:{summary}",
        f"DTSTART;VALUE=DATE:{start:%Y%m%d}",
        f"DTEND;VALUE=DATE:{end:%Y%m%d}",
        "END:VEVENT",
    ])


def ics(*events: str) -> bytes:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//HomeOS tests//EN", *events, "END:VCALENDAR"]
    return "\r\n".join(lines).encode()


def at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute)


def schedule(*events: str, today: date = TODAY, now: datetime | None = None):
    calendar = icalendar.Calendar.from_ical(ics(*events))
    now = now or datetime(today.year, today.month, today.day, 7, 0, tzinfo=LONDON)
    return service.build_schedule(calendar, today, now)


def day_shifts(days, offset):
    return [(s.title, s.start_time, s.end_time, s.all_day, s.ends_next_day) for s in days[offset].shifts]


# --- Building the schedule ---


def test_groups_shifts_by_start_day_for_seven_days():
    days, ongoing = schedule(
        timed("Early shift", at(TODAY, 8), at(TODAY, 16)),
        timed("Night 2 shift", at(TODAY + timedelta(days=1), 22), at(TODAY + timedelta(days=2), 8, 30)),
        timed("Late 2 shift", at(TODAY + timedelta(days=3), 14), at(TODAY + timedelta(days=3), 22)),
        timed("Too far ahead", at(TODAY + timedelta(days=8), 8), at(TODAY + timedelta(days=8), 16)),
        timed("Already over", at(TODAY - timedelta(days=2), 8), at(TODAY - timedelta(days=2), 16)),
    )
    assert [d.date for d in days] == [TODAY + timedelta(days=i) for i in range(7)]
    assert day_shifts(days, 0) == [("Early shift", "08:00", "16:00", False, False)]
    assert day_shifts(days, 1) == [("Night 2 shift", "22:00", "08:30", False, True)]
    assert day_shifts(days, 2) == []
    assert day_shifts(days, 3) == [("Late 2 shift", "14:00", "22:00", False, False)]
    assert sum(len(d.shifts) for d in days) == 3
    assert ongoing is None


def test_night_shift_from_yesterday_shows_until_it_ends():
    night = timed("Night 2 shift", at(TODAY - timedelta(days=1), 22), at(TODAY, 8, 30))

    days, ongoing = schedule(night, now=datetime(2026, 12, 29, 7, 0, tzinfo=LONDON))
    assert ongoing is not None and (ongoing.title, ongoing.end_time) == ("Night 2 shift", "08:30")
    assert all(not d.shifts for d in days)

    _, ongoing = schedule(night, now=datetime(2026, 12, 29, 9, 0, tzinfo=LONDON))
    assert ongoing is None


def test_shift_ending_at_midnight_is_not_marked_next_day():
    days, _ = schedule(timed("Twilight 2 shift", at(TODAY, 16), at(TODAY + timedelta(days=1), 0)))
    assert day_shifts(days, 0) == [("Twilight 2 shift", "16:00", "00:00", False, False)]


def test_all_day_entries_cover_each_day_and_come_first():
    days, _ = schedule(
        timed("Early shift", at(TODAY + timedelta(days=1), 8), at(TODAY + timedelta(days=1), 16)),
        all_day("Annual leave", TODAY + timedelta(days=1), TODAY + timedelta(days=3)),
    )
    assert day_shifts(days, 1) == [
        ("Annual leave", None, None, True, False),
        ("Early shift", "08:00", "16:00", False, False),
    ]
    assert day_shifts(days, 2) == [("Annual leave", None, None, True, False)]
    assert day_shifts(days, 3) == []


def test_cancelled_shifts_are_hidden():
    days, _ = schedule(timed("Early shift", at(TODAY, 8), at(TODAY, 16), "STATUS:CANCELLED"))
    assert day_shifts(days, 0) == []


def test_repeating_shifts_are_expanded():
    days, _ = schedule(timed("SPA shift", at(TODAY, 9), at(TODAY, 17), "RRULE:FREQ=DAILY;COUNT=3"))
    assert [len(d.shifts) for d in days] == [1, 1, 1, 0, 0, 0, 0]


def test_utc_times_are_shown_in_local_time():
    # 07:00 UTC is 08:00 in London during British Summer Time
    summer = date(2027, 7, 1)
    event = "\r\n".join([
        "BEGIN:VEVENT", f"UID:{uuid4()}", "DTSTAMP:20261201T000000Z", "SUMMARY:Early shift",
        "DTSTART:20270701T070000Z", "DTEND:20270701T150000Z", "END:VEVENT",
    ])
    days, _ = schedule(event, today=summer)
    assert day_shifts(days, 0) == [("Early shift", "08:00", "16:00", False, False)]


def test_shifts_on_the_same_day_are_in_time_order():
    days, _ = schedule(
        timed("Evening", at(TODAY, 18), at(TODAY, 21)),
        timed("Morning", at(TODAY, 8), at(TODAY, 12)),
    )
    assert [s.title for s in days[0].shifts] == ["Morning", "Evening"]


def test_a_broken_repeating_shift_is_skipped():
    days, _ = schedule(
        timed("Broken", at(TODAY, 8), at(TODAY, 16), "RRULE:FREQ=SOMETIMES"),
        timed("Early shift", at(TODAY + timedelta(days=1), 8), at(TODAY + timedelta(days=1), 16)),
    )
    assert [s.title for d in days for s in d.shifts] == ["Early shift"]


def test_long_all_day_entries_only_cover_the_days_shown():
    days, _ = schedule(all_day("Career break", date(2020, 1, 1), date(2035, 1, 1)))
    assert [len(d.shifts) for d in days] == [1] * 7


# --- Settings ---


def test_blank_link_means_the_card_is_off():
    assert Settings(_env_file=None, SHIFT_CALENDAR_URL="   ").SHIFT_CALENDAR_URL is None
    assert Settings(_env_file=None, SHIFT_CALENDAR_URL="").SHIFT_CALENDAR_URL is None


def test_http_request_logging_is_quiet():
    # httpx logs full URLs at INFO, which would put secret calendar links in the logs
    setup_logging()
    assert logging.getLogger("httpx").getEffectiveLevel() >= logging.WARNING
    assert logging.getLogger("httpcore").getEffectiveLevel() >= logging.WARNING


# --- API ---


@pytest.fixture
def link(monkeypatch):
    monkeypatch.setattr(settings, "SHIFT_CALENDAR_URL", SecretStr(LINK))
    monkeypatch.setattr(settings, "SHIFT_CALENDAR_TITLE", "On-call rota")


def todays_calendar() -> bytes:
    today = date.today()
    return ics(timed("Early shift", at(today, 8), at(today, 16)))


@pytest.fixture
def feed(monkeypatch):
    """Replace the download and record each URL requested."""
    calls = []

    async def fake_download(url):
        calls.append(url)
        return todays_calendar()

    monkeypatch.setattr(service, "_download", fake_download)
    return calls


@pytest.mark.asyncio
async def test_card_is_off_without_a_link(client, monkeypatch, feed):
    monkeypatch.setattr(settings, "SHIFT_CALENDAR_URL", None)
    response = await client.get("/api/v1/shifts")
    assert response.status_code == 200
    assert response.json()["enabled"] is False
    assert feed == []


@pytest.mark.asyncio
async def test_schedule_is_returned_without_the_link(client, link, feed):
    response = await client.get("/api/v1/shifts")
    data = response.json()
    assert data["enabled"] is True
    assert data["title"] == "On-call rota"
    assert len(data["days"]) == 7
    assert data["days"][0]["shifts"][0]["title"] == "Early shift"
    assert data["stale"] is False and data["error"] is False
    assert SECRET not in response.text
    assert feed == [LINK]


@pytest.mark.asyncio
async def test_calendar_is_cached_between_requests(client, link, feed):
    await client.get("/api/v1/shifts")
    await client.get("/api/v1/shifts")
    assert len(feed) == 1


@pytest.mark.asyncio
async def test_calendar_is_fetched_again_every_hour(client, link, feed):
    await client.get("/api/v1/shifts")

    service._last_attempt -= timedelta(minutes=59)
    await client.get("/api/v1/shifts")
    assert len(feed) == 1

    service._last_attempt -= timedelta(minutes=2)
    await client.get("/api/v1/shifts")
    assert len(feed) == 2


@pytest.mark.asyncio
async def test_pull_to_refresh_fetches_straight_away(client, link, feed):
    await client.get("/api/v1/shifts")
    service._last_attempt -= timedelta(minutes=2)

    response = await client.get("/api/v1/shifts", params={"refresh": "true"})
    assert response.status_code == 200
    assert len(feed) == 2


@pytest.mark.asyncio
async def test_pull_to_refresh_is_limited_to_once_a_minute(client, link, feed):
    await client.get("/api/v1/shifts")
    await client.get("/api/v1/shifts", params={"refresh": "true"})
    await client.get("/api/v1/shifts", params={"refresh": "true"})
    assert len(feed) == 1


@pytest.mark.asyncio
async def test_webcal_links_are_fetched_over_https(client, monkeypatch, feed):
    monkeypatch.setattr(settings, "SHIFT_CALENDAR_URL", SecretStr("webcal://rota.example/cal.ics"))
    await client.get("/api/v1/shifts")
    assert feed == ["https://rota.example/cal.ics"]


@pytest.mark.asyncio
async def test_failed_update_keeps_the_last_copy_and_hides_the_link(client, link, feed, monkeypatch, caplog):
    first = (await client.get("/api/v1/shifts")).json()

    async def failing_download(url):
        request = httpx.Request("GET", url)
        raise httpx.HTTPStatusError(f"Server error for url '{url}'", request=request,
                                    response=httpx.Response(500, request=request))

    monkeypatch.setattr(service, "_download", failing_download)
    service._last_attempt -= timedelta(minutes=61)
    with caplog.at_level(logging.INFO):
        response = await client.get("/api/v1/shifts")

    data = response.json()
    assert data["stale"] is True
    assert data["days"] == first["days"]
    assert any("HTTP 500" in r.getMessage() for r in caplog.records)
    assert all(SECRET not in r.getMessage() for r in caplog.records)
    assert SECRET not in response.text


@pytest.mark.asyncio
async def test_first_failure_shows_an_error_and_hides_the_link(client, link, monkeypatch, caplog):
    async def unreachable(url):
        raise httpx.ConnectError(f"could not connect to {url}")

    monkeypatch.setattr(service, "_download", unreachable)
    with caplog.at_level(logging.INFO):
        response = await client.get("/api/v1/shifts")

    data = response.json()
    assert data["enabled"] is True and data["error"] is True and data["days"] == []
    assert any("ConnectError" in r.getMessage() for r in caplog.records)
    assert all(SECRET not in r.getMessage() for r in caplog.records)
    assert SECRET not in response.text


@pytest.mark.asyncio
async def test_failed_update_is_retried_after_a_few_minutes(client, link, monkeypatch):
    calls = []

    async def unreachable(url):
        calls.append(url)
        raise httpx.ConnectError("unreachable")

    monkeypatch.setattr(service, "_download", unreachable)
    await client.get("/api/v1/shifts")
    await client.get("/api/v1/shifts")
    assert len(calls) == 1

    service._last_attempt -= timedelta(minutes=6)
    await client.get("/api/v1/shifts")
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_requests_during_the_first_download_wait_for_it(client, link, monkeypatch):
    calls = []

    async def slow_download(url):
        calls.append(url)
        await asyncio.sleep(0.05)
        return todays_calendar()

    monkeypatch.setattr(service, "_download", slow_download)
    week, rota = await asyncio.gather(client.get("/api/v1/shifts"), client.get("/api/v1/shifts/rota"))

    assert len(calls) == 1
    assert week.json()["error"] is False and week.json()["days"][0]["shifts"]
    assert rota.json()["error"] is False and rota.json()["days"]


@pytest.mark.asyncio
async def test_unreadable_calendar_shows_an_error_instead_of_failing(client, link, monkeypatch, caplog):
    async def broken_feed(url):
        today = date.today()
        return ics(timed("Clinic", at(today, 9), at(today, 17), "RRULE:FREQ=DAILY;UNTIL=notadate"))

    monkeypatch.setattr(service, "_download", broken_feed)
    with caplog.at_level(logging.INFO):
        week = await client.get("/api/v1/shifts")
        rota = await client.get("/api/v1/shifts/rota")

    for response in (week, rota):
        assert response.status_code == 200
        assert response.json()["error"] is True and response.json()["days"] == []
        assert SECRET not in response.text
    assert any("could not be read" in r.getMessage() for r in caplog.records)
    assert all(SECRET not in r.getMessage() for r in caplog.records)


# --- Shift kinds and labels ---


@pytest.mark.parametrize(
    ("title", "ends_next_day", "kind"),
    [
        ("Early shift", False, "early"),
        ("£Early shift", False, "early"),
        ("Late 1 shift", False, "late"),
        ("Twilight 2 shift", False, "late"),
        ("Night 2 shift", True, "night"),
        ("Midshift 1 shift", False, "day"),
        ("Long day", False, "day"),
        ("SPA 2 shift", False, "other"),
        ("AL", False, "leave"),
        ("Annual leave", False, "leave"),
        ("On call", True, "night"),
        ("On call", False, "other"),
    ],
)
def test_shift_kind_comes_from_the_name(title, ends_next_day, kind):
    assert service.shift_kind(title, ends_next_day) == kind


@pytest.mark.parametrize(
    ("title", "label"),
    [
        ("Late 1 shift", "L1"),
        ("Midshift 1 shift", "M1"),
        ("Twilight 2 shift", "T2"),
        ("Night 2 shift", "N2"),
        ("Early shift", "E"),
        ("£Early shift", "£E"),
        ("SPA 2 shift", "SPA2"),
        ("AL", "AL"),
        ("Annual leave", "AL"),
        ("On call", "OC"),
    ],
)
def test_short_label_comes_from_the_name(title, label):
    assert service.short_label(title) == label


def test_week_shifts_carry_kind_and_label():
    days, _ = schedule(timed("Night 2 shift", at(TODAY, 22), at(TODAY + timedelta(days=1), 8, 30)))
    shift = days[0].shifts[0]
    assert (shift.kind, shift.short) == ("night", "N2")


# --- Full rota ---


def rota(*events: str, today: date = TODAY):
    return service.build_rota(icalendar.Calendar.from_ical(ics(*events)), today)


def test_rota_covers_this_month_to_the_end_of_the_published_rota():
    result = rota(
        timed("Before this month", at(date(2026, 11, 25), 8), at(date(2026, 11, 25), 16)),
        timed("Early shift", at(date(2026, 12, 3), 8), at(date(2026, 12, 3), 16)),
        timed("Late 1 shift", at(date(2026, 12, 30), 12), at(date(2026, 12, 30), 20)),
        timed("Night 2 shift", at(date(2027, 2, 10), 22), at(date(2027, 2, 11), 8, 30)),
    )
    assert result.start == date(2026, 12, 1)
    assert result.end == date(2027, 2, 10)
    assert [d.date for d in result.days] == [date(2026, 12, 3), date(2026, 12, 30), date(2027, 2, 10)]
    assert result.days[2].shifts[0].ends_next_day is True


def test_rota_has_an_end_even_for_endless_repeats():
    result = rota(timed("Clinic", at(date(2026, 12, 1), 9), at(date(2026, 12, 1), 17), "RRULE:FREQ=WEEKLY"))
    assert result.end <= date(2026, 12, 1) + timedelta(days=service.ROTA_MAX_DAYS)
    assert 50 <= len(result.days) <= 54


def test_rota_has_an_end_even_for_a_long_all_day_entry():
    result = rota(all_day("Career break", date(2026, 12, 20), date(2035, 1, 1)))
    assert result.end < date(2026, 12, 1) + timedelta(days=service.ROTA_MAX_DAYS)
    assert result.days[0].date == date(2026, 12, 20)


def test_empty_rota():
    result = rota()
    assert (result.start, result.end, result.days) == (date(2026, 12, 1), None, [])


def test_next_weekend_off_skips_working_weekends():
    result = rota(
        # Sat 2 Jan: working
        timed("Early shift", at(date(2027, 1, 2), 8), at(date(2027, 1, 2), 16)),
        # Fri 8 Jan night runs into Sat 9 Jan
        timed("Night 2 shift", at(date(2027, 1, 8), 22), at(date(2027, 1, 9), 8, 30)),
        # Weekend of 16-17 Jan is free; the rota goes on to 20 Jan
        timed("Late 1 shift", at(date(2027, 1, 20), 12), at(date(2027, 1, 20), 20)),
    )
    assert result.next_weekend_off == date(2027, 1, 16)


def test_no_weekend_off_beyond_the_published_rota():
    result = rota(
        timed("Early shift", at(date(2027, 1, 2), 8), at(date(2027, 1, 2), 16)),
        timed("Early shift", at(date(2027, 1, 3), 8), at(date(2027, 1, 3), 16)),
    )
    assert result.next_weekend_off is None


def test_next_leave_ignores_leave_already_taken():
    result = rota(
        timed("AL", at(date(2026, 12, 10), 9), at(date(2026, 12, 10), 17)),
        timed("AL", at(date(2027, 1, 12), 9), at(date(2027, 1, 12), 17)),
        all_day("Annual leave", date(2027, 2, 1), date(2027, 2, 3)),
    )
    assert result.next_leave == date(2027, 1, 12)


@pytest.mark.asyncio
async def test_rota_endpoint_is_off_without_a_link(client, monkeypatch, feed):
    monkeypatch.setattr(settings, "SHIFT_CALENDAR_URL", None)
    response = await client.get("/api/v1/shifts/rota")
    assert response.json()["enabled"] is False
    assert feed == []


@pytest.mark.asyncio
async def test_rota_endpoint_shares_the_cached_calendar_and_hides_the_link(client, link, feed):
    await client.get("/api/v1/shifts")
    response = await client.get("/api/v1/shifts/rota")
    data = response.json()
    assert data["enabled"] is True and data["title"] == "On-call rota"
    assert data["start"] == date.today().replace(day=1).isoformat()
    assert data["days"][0]["shifts"][0]["kind"] == "early"
    assert len(feed) == 1
    assert SECRET not in response.text


@pytest.mark.asyncio
async def test_rota_endpoint_shows_an_error_when_the_calendar_never_loaded(client, link, monkeypatch):
    async def unreachable(url):
        raise httpx.ConnectError(f"could not connect to {url}")

    monkeypatch.setattr(service, "_download", unreachable)
    response = await client.get("/api/v1/shifts/rota")
    data = response.json()
    assert data["error"] is True and data["days"] == []
    assert SECRET not in response.text
