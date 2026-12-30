import httpx
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.modules.weather import service


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture(autouse=True)
def reset_cache():
    service._cache.clear()
    yield
    service._cache.clear()


def fake_forecast() -> dict:
    return {
        "current": {
            "temperature_2m": 7.36,
            "apparent_temperature": 4.12,
            "weather_code": 3,
            "wind_speed_10m": 14.04,
            "is_day": 0,
        },
        "daily": {
            "temperature_2m_max": [9.1],
            "temperature_2m_min": [2.4],
            "precipitation_probability_max": [35],
        },
    }


@pytest.fixture
def open_meteo(monkeypatch):
    """Replace the Open-Meteo call, so the tests don't depend on the real service."""
    calls = []

    async def fake_request(params):
        calls.append(params)
        return fake_forecast()

    monkeypatch.setattr(service, "_request_forecast", fake_request)
    return calls


@pytest.mark.asyncio
async def test_weather_response_shape(client, open_meteo):
    response = await client.get("/api/v1/weather")
    assert response.status_code == 200
    data = response.json()
    assert data["temperature"] == 7.4
    assert data["feels_like"] == 4.1
    assert data["wind_speed"] == 14.0
    assert (data["temp_high"], data["temp_low"], data["rain_chance"]) == (9.1, 2.4, 35)
    assert data["condition"] == "Overcast"
    assert isinstance(data["icon"], str)
    assert data["is_day"] is False


@pytest.mark.asyncio
async def test_weather_is_cached(client, open_meteo):
    await client.get("/api/v1/weather")
    await client.get("/api/v1/weather")
    assert len(open_meteo) == 1


@pytest.mark.asyncio
async def test_weather_unavailable_without_a_saved_copy(client, monkeypatch):
    async def unreachable(params):
        raise httpx.ConnectError("Open-Meteo unreachable")

    monkeypatch.setattr(service, "_request_forecast", unreachable)
    response = await client.get("/api/v1/weather")
    assert response.status_code == 200
    assert response.json()["condition"] == "Unavailable"
