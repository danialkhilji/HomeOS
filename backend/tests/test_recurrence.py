import time
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.core.database import Base, engine, async_session_factory
from app.modules.tasks import recurrence
from app.modules.tasks.recurrence import reset_recurring_tasks


@pytest.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def server_time(monkeypatch):
    """Run the reset as if the server were in *zone* (TZ) and its clock showed *local*."""

    def _set(zone: str, local: datetime) -> None:
        monkeypatch.setenv("TZ", zone)
        time.tzset()
        moment = local.replace(tzinfo=ZoneInfo(zone))

        class FixedDatetime(datetime):
            @classmethod
            def now(cls, tz=None):
                return moment.astimezone(tz) if tz else moment.astimezone().replace(tzinfo=None)

        monkeypatch.setattr(recurrence, "datetime", FixedDatetime)

    yield _set
    monkeypatch.undo()
    time.tzset()


async def _completed_task(client, recurrence_value: str) -> None:
    task = (await client.post("/api/v1/tasks", json={"title": "Bins", "recurrence": recurrence_value})).json()
    await client.patch(f"/api/v1/tasks/{task['id']}/toggle")


async def _run_reset() -> None:
    async with async_session_factory() as session:
        await reset_recurring_tasks(session)
        await session.commit()


@pytest.mark.asyncio
async def test_daily_recurrence_resets_completed(client):
    task = (await client.post("/api/v1/tasks", json={"title": "Dishes", "recurrence": "daily"})).json()
    await client.patch(f"/api/v1/tasks/{task['id']}/toggle")

    tasks = (await client.get("/api/v1/tasks")).json()
    assert tasks[0]["is_completed"] is True

    async with async_session_factory() as session:
        await reset_recurring_tasks(session)
        await session.commit()

    tasks = (await client.get("/api/v1/tasks")).json()
    assert tasks[0]["is_completed"] is False
    assert tasks[0]["completed_at"] is None


@pytest.mark.asyncio
async def test_daily_recurrence_skips_incomplete(client):
    await client.post("/api/v1/tasks", json={"title": "Dishes", "recurrence": "daily"})

    async with async_session_factory() as session:
        await reset_recurring_tasks(session)
        await session.commit()

    tasks = (await client.get("/api/v1/tasks")).json()
    assert tasks[0]["is_completed"] is False


@pytest.mark.asyncio
async def test_non_recurring_task_not_reset(client):
    task = (await client.post("/api/v1/tasks", json={"title": "Dishes", "recurrence": "none"})).json()
    await client.patch(f"/api/v1/tasks/{task['id']}/toggle")

    async with async_session_factory() as session:
        await reset_recurring_tasks(session)
        await session.commit()

    tasks = (await client.get("/api/v1/tasks")).json()
    assert tasks[0]["is_completed"] is True


@pytest.mark.asyncio
async def test_recurrence_preserves_task_data(client):
    member = (await client.post("/api/v1/members", json={"name": "Danial", "colour": "#2563eb"})).json()
    task = (await client.post("/api/v1/tasks", json={
        "title": "Dishes",
        "assigned_to": member["id"],
        "recurrence": "daily",
    })).json()
    await client.patch(f"/api/v1/tasks/{task['id']}/toggle")

    async with async_session_factory() as session:
        await reset_recurring_tasks(session)
        await session.commit()

    tasks = (await client.get("/api/v1/tasks")).json()
    assert tasks[0]["title"] == "Dishes"
    assert tasks[0]["assigned_to"] == member["id"]
    assert tasks[0]["recurrence"] == "daily"
    assert tasks[0]["is_completed"] is False


# The scheduler fires the reset at 00:01 in the server's local time (TZ). In London summer time
# and in zones ahead of UTC, that moment is still the previous day in UTC.


@pytest.mark.asyncio
@pytest.mark.parametrize("zone", ["Europe/London", "Asia/Karachi"])
async def test_weekly_resets_at_local_monday(client, server_time, zone):
    await _completed_task(client, "weekly")

    # Monday 1 June 2026 00:01 local is still Sunday in UTC (23:01 for London, 19:01 for Karachi)
    server_time(zone, datetime(2026, 6, 1, 0, 1))
    await _run_reset()

    tasks = (await client.get("/api/v1/tasks")).json()
    assert tasks[0]["is_completed"] is False


@pytest.mark.asyncio
async def test_weekly_not_reset_on_local_tuesday(client, server_time):
    await _completed_task(client, "weekly")

    # Tuesday 2 June 2026 00:01 in London summer time is still Monday 23:01 UTC
    server_time("Europe/London", datetime(2026, 6, 2, 0, 1))
    await _run_reset()

    tasks = (await client.get("/api/v1/tasks")).json()
    assert tasks[0]["is_completed"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize("zone", ["Europe/London", "Asia/Karachi"])
async def test_monthly_resets_on_local_first(client, server_time, zone):
    await _completed_task(client, "monthly")

    # 1 July 2026 00:01 local is still 30 June in UTC
    server_time(zone, datetime(2026, 7, 1, 0, 1))
    await _run_reset()

    tasks = (await client.get("/api/v1/tasks")).json()
    assert tasks[0]["is_completed"] is False


@pytest.mark.asyncio
async def test_monthly_not_reset_on_local_second(client, server_time):
    await _completed_task(client, "monthly")

    # 2 July 2026 00:01 in London summer time is still 1 July 23:01 UTC
    server_time("Europe/London", datetime(2026, 7, 2, 0, 1))
    await _run_reset()

    tasks = (await client.get("/api/v1/tasks")).json()
    assert tasks[0]["is_completed"] is True
