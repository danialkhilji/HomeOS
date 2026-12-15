from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.prayer.models import PrayerSettings
from app.modules.prayer.schemas import PrayerSettingsSchema, PrayerTime, PrayerTimesResponse

logger = get_logger(__name__)

ALADHAN_URL = "https://api.aladhan.com/v1/timings"
PRAYER_NAMES = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]
# Order AlAdhan expects for the comma-separated "tune" offsets
TUNE_ORDER = ["Imsak", "Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Sunset", "Isha", "Midnight"]
SETTINGS_ID = 1

_cache: PrayerTimesResponse | None = None
# Time zone of the configured location as reported by AlAdhan, so the current prayer
# is right even when the server clock is set to a different zone
_timezone: ZoneInfo | None = None


def _to_12h(time_24h: str) -> str:
    hour, minute = map(int, time_24h.split(":"))
    period = "AM" if hour < 12 else "PM"
    display_hour = hour % 12 or 12
    return f"{display_hour}:{minute:02d} {period}"


def _to_minutes(prayer: PrayerTime) -> int:
    time_str = prayer.time.replace(" AM", "").replace(" PM", "")
    hour, minute = map(int, time_str.split(":"))
    if "PM" in prayer.time and hour != 12:
        hour += 12
    if "AM" in prayer.time and hour == 12:
        hour = 0
    return hour * 60 + minute


def _find_current_prayer(prayers: list[PrayerTime], tz: ZoneInfo | None = None) -> str | None:
    now = datetime.now(tz)
    current_minutes = now.hour * 60 + now.minute

    current = None
    for prayer in prayers:
        if _to_minutes(prayer) <= current_minutes:
            current = prayer.name

    return current


def _parse_timezone(name: str | None) -> ZoneInfo | None:
    if not name:
        return None
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        logger.warning("Unknown time zone %r from AlAdhan, using server time", name)
        return None


def build_params(prayer_settings: PrayerSettingsSchema) -> dict[str, float | int | str]:
    params: dict[str, float | int | str] = {
        "latitude": settings.WEATHER_LATITUDE,
        "longitude": settings.WEATHER_LONGITUDE,
        "school": prayer_settings.school,
    }
    # Leaving the method out lets AlAdhan pick the nearest authority
    if prayer_settings.method is not None:
        params["method"] = prayer_settings.method

    offsets = {
        "Fajr": prayer_settings.fajr_offset,
        "Dhuhr": prayer_settings.dhuhr_offset,
        "Asr": prayer_settings.asr_offset,
        "Maghrib": prayer_settings.maghrib_offset,
        "Isha": prayer_settings.isha_offset,
    }
    params["tune"] = ",".join(str(offsets.get(name, 0)) for name in TUNE_ORDER)
    return params


async def get_settings(db: AsyncSession) -> PrayerSettingsSchema:
    row = await db.get(PrayerSettings, SETTINGS_ID)
    if row is None:
        return PrayerSettingsSchema()
    return PrayerSettingsSchema.model_validate(row)


async def update_settings(db: AsyncSession, data: PrayerSettingsSchema) -> PrayerSettingsSchema:
    global _cache

    row = await db.get(PrayerSettings, SETTINGS_ID)
    if row is None:
        row = PrayerSettings(id=SETTINGS_ID)
        db.add(row)

    for field, value in data.model_dump().items():
        setattr(row, field, value)
    await db.flush()

    # Refetch in this session so the new times are cached before the response is sent
    _cache = None
    await fetch_prayer_times(db)
    return PrayerSettingsSchema.model_validate(row)


async def _request_timings(params: dict[str, float | int | str]) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        response = await client.get(ALADHAN_URL, params=params)
        response.raise_for_status()
        return response.json()["data"]


async def fetch_prayer_times(db: AsyncSession) -> PrayerTimesResponse:
    global _cache, _timezone

    try:
        params = build_params(await get_settings(db))
        data = await _request_timings(params)

        timings = data["timings"]
        prayers = []
        for name in PRAYER_NAMES:
            raw_time = timings.get(name, "")
            if raw_time:
                clean_time = raw_time.split(" ")[0]
                prayers.append(PrayerTime(name=name, time=_to_12h(clean_time)))

        hijri = data["date"]["hijri"]
        hijri_date = f"{hijri['day']} {hijri['month']['en']} {hijri['year']}"

        meta = data.get("meta", {})
        _timezone = _parse_timezone(meta.get("timezone"))
        method_name = meta.get("method", {}).get("name")

        _cache = PrayerTimesResponse(
            prayers=prayers,
            current_prayer=_find_current_prayer(prayers, _timezone),
            hijri_date=hijri_date,
            method_name=method_name,
        )
        logger.info("Prayer times updated: %d prayers fetched", len(prayers))

    except Exception:
        logger.exception("Failed to fetch prayer times")
        if _cache is None:
            _cache = PrayerTimesResponse(prayers=[], current_prayer=None)

    return _cache


async def get_prayer_times(db: AsyncSession) -> PrayerTimesResponse:
    # An empty cache means the last fetch failed, so try again
    if _cache is not None and _cache.prayers:
        return _cache.model_copy(
            update={"current_prayer": _find_current_prayer(_cache.prayers, _timezone)}
        )
    return await fetch_prayer_times(db)
