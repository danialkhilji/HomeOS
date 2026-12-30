from datetime import datetime
from zoneinfo import ZoneInfo

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from app.core.database import Base, async_session_factory, engine
from app.main import app
from app.modules.prayer import service
from app.modules.prayer.models import PrayerSettings
from app.modules.prayer.schemas import PrayerSettingsSchema, PrayerTime

PRAYER_NAMES = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]
SETTINGS_URL = "/api/v1/prayer-times/settings"
DEFAULTS = PrayerSettingsSchema().model_dump()

# The values that were hardcoded before prayer settings existed
MOONSIGHTING_HANAFI = {
    "method": 15,
    "school": 1,
    "fajr_offset": 0,
    "dhuhr_offset": 5,
    "asr_offset": 0,
    "maghrib_offset": 5,
    "isha_offset": 24,
}


@pytest.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture(autouse=True)
def reset_cache():
    service._cache = None
    service._timezone = None
    yield
    service._cache = None
    service._timezone = None


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


def fake_timings(timezone="Europe/London", method_name="Muslim World League"):
    return {
        "timings": {
            "Fajr": "06:05 (GMT)",
            "Sunrise": "07:52 (GMT)",
            "Dhuhr": "11:56 (GMT)",
            "Asr": "13:38 (GMT)",
            "Maghrib": "15:51 (GMT)",
            "Isha": "17:45 (GMT)",
        },
        "date": {"hijri": {"day": "17", "month": {"en": "Jumada al-akhirah"}, "year": "1448"}},
        "meta": {"timezone": timezone, "method": {"id": 3, "name": method_name}},
    }


@pytest.fixture
def aladhan(monkeypatch):
    """Replace the AlAdhan call and record the params of each request."""
    calls = []

    async def fake_request(params):
        calls.append(params)
        return fake_timings()

    monkeypatch.setattr(service, "_request_timings", fake_request)
    return calls


# --- Response shape ---


@pytest.mark.asyncio
async def test_prayer_times_response_shape(client, aladhan):
    response = await client.get("/api/v1/prayer-times")
    assert response.status_code == 200
    data = response.json()
    assert "prayers" in data
    assert "current_prayer" in data
    assert "hijri_date" in data
    assert "method_name" in data
    assert isinstance(data["prayers"], list)
    assert len(data["prayers"]) == 5
    for prayer in data["prayers"]:
        assert "name" in prayer
        assert "time" in prayer
        assert prayer["name"] in PRAYER_NAMES


# --- Request building ---


def test_build_params_defaults_to_auto_method():
    params = service.build_params(PrayerSettingsSchema())
    assert "method" not in params
    assert params["school"] == 0
    assert params["tune"] == "0,0,0,0,0,0,0,0,0"


def test_build_params_matches_previous_hardcoded_values():
    params = service.build_params(PrayerSettingsSchema(**MOONSIGHTING_HANAFI))
    assert params["method"] == 15
    assert params["school"] == 1
    assert params["tune"] == "0,0,0,5,0,5,0,24,0"


def test_build_params_negative_offsets():
    params = service.build_params(PrayerSettingsSchema(fajr_offset=-10, asr_offset=-3))
    assert params["tune"] == "0,-10,0,0,-3,0,0,0,0"


# --- Settings API ---


@pytest.mark.asyncio
async def test_get_settings_before_save_returns_defaults(client):
    response = await client.get(SETTINGS_URL)
    assert response.status_code == 200
    assert response.json() == DEFAULTS
    assert DEFAULTS["method"] is None


@pytest.mark.asyncio
async def test_put_settings_creates_then_updates_single_row(client, aladhan):
    first = await client.put(SETTINGS_URL, json=MOONSIGHTING_HANAFI)
    assert first.status_code == 200
    assert first.json() == MOONSIGHTING_HANAFI

    updated = {**MOONSIGHTING_HANAFI, "method": None, "isha_offset": 10}
    second = await client.put(SETTINGS_URL, json=updated)
    assert second.status_code == 200

    assert (await client.get(SETTINGS_URL)).json() == updated
    async with async_session_factory() as session:
        count = await session.scalar(select(func.count()).select_from(PrayerSettings))
    assert count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "override",
    [
        {"method": 6},
        {"method": 99},
        {"method": -1},
        {"school": 2},
        {"isha_offset": 61},
        {"fajr_offset": -61},
    ],
)
async def test_put_settings_rejects_invalid_values(client, aladhan, override):
    response = await client.put(SETTINGS_URL, json={**MOONSIGHTING_HANAFI, **override})
    assert response.status_code == 422
    assert (await client.get(SETTINGS_URL)).json() == DEFAULTS
    assert aladhan == []


@pytest.mark.asyncio
async def test_methods_endpoint_lists_known_methods(client):
    response = await client.get("/api/v1/prayer-times/methods")
    assert response.status_code == 200
    methods = {m["id"]: m["name"] for m in response.json()}
    assert methods[15] == "Moonsighting Committee Worldwide (Moonsighting.com)"
    assert 6 not in methods
    assert 99 not in methods


# --- Fetching and caching ---


@pytest.mark.asyncio
async def test_saving_settings_refetches_with_new_params(client, aladhan):
    await client.get("/api/v1/prayer-times")
    assert "method" not in aladhan[-1]

    await client.put(SETTINGS_URL, json=MOONSIGHTING_HANAFI)
    assert aladhan[-1]["method"] == 15
    assert aladhan[-1]["school"] == 1
    assert aladhan[-1]["tune"] == "0,0,0,5,0,5,0,24,0"

    # The refetch on save fills the cache, so the dashboard doesn't call AlAdhan again
    calls_after_save = len(aladhan)
    response = await client.get("/api/v1/prayer-times")
    assert len(response.json()["prayers"]) == 5
    assert len(aladhan) == calls_after_save


@pytest.mark.asyncio
async def test_prayer_times_include_method_name_and_timezone(client, aladhan):
    data = (await client.get("/api/v1/prayer-times")).json()
    assert data["method_name"] == "Muslim World League"
    assert [p["name"] for p in data["prayers"]] == PRAYER_NAMES
    assert data["prayers"][0]["time"] == "6:05 AM"
    assert service._timezone == ZoneInfo("Europe/London")


@pytest.mark.asyncio
async def test_unknown_timezone_falls_back_to_server_time(client, monkeypatch):
    async def fake_request(params):
        return fake_timings(timezone="Not/AZone")

    monkeypatch.setattr(service, "_request_timings", fake_request)
    response = await client.get("/api/v1/prayer-times")
    assert response.status_code == 200
    assert len(response.json()["prayers"]) == 5
    assert service._timezone is None


@pytest.mark.asyncio
async def test_failed_fetch_is_retried_on_next_request(client, monkeypatch):
    calls = []

    async def flaky_request(params):
        calls.append(params)
        if len(calls) == 1:
            raise httpx.ConnectError("AlAdhan unreachable")
        return fake_timings()

    monkeypatch.setattr(service, "_request_timings", flaky_request)
    first = await client.get("/api/v1/prayer-times")
    assert first.json()["prayers"] == []

    second = await client.get("/api/v1/prayer-times")
    assert len(second.json()["prayers"]) == 5


# --- Current prayer ---


def test_current_prayer_uses_location_timezone(monkeypatch):
    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            moment = datetime(2026, 12, 8, 12, 0, tzinfo=ZoneInfo("UTC"))
            return moment.astimezone(tz) if tz else moment.replace(tzinfo=None)

    monkeypatch.setattr(service, "datetime", FixedDatetime)
    prayers = [
        PrayerTime(name="Fajr", time="5:00 AM"),
        PrayerTime(name="Dhuhr", time="12:30 PM"),
        PrayerTime(name="Asr", time="3:30 PM"),
        PrayerTime(name="Maghrib", time="5:15 PM"),
        PrayerTime(name="Isha", time="6:45 PM"),
    ]
    # 12:00 UTC is 12:00 in London (GMT) and 17:00 in Karachi
    assert service._find_current_prayer(prayers, ZoneInfo("Europe/London")) == "Fajr"
    assert service._find_current_prayer(prayers, ZoneInfo("Asia/Karachi")) == "Asr"
