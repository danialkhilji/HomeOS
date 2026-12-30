import time
from datetime import UTC, datetime

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.core.database import Base, async_session_factory, engine
from app.modules.tasks.models import Task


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
def server_zone(monkeypatch):
    """Run the server in the given time zone, as Docker Compose does through TZ."""

    def _set(zone: str) -> None:
        monkeypatch.setenv("TZ", zone)
        time.tzset()

    yield _set
    monkeypatch.undo()
    time.tzset()


async def _add_task(title: str, recurrence: str, created_at: datetime) -> None:
    # created_at is stored as UTC wall time, like the CURRENT_TIMESTAMP server default
    async with async_session_factory() as session:
        session.add(Task(title=title, recurrence=recurrence, created_at=created_at))
        await session.commit()


@pytest.mark.asyncio
async def test_tasks_by_date_with_reminder(client):
    await client.post("/api/v1/tasks", json={
        "title": "Dentist",
        "reminder_at": "2026-08-15T14:00:00",
    })
    await client.post("/api/v1/tasks", json={
        "title": "Meeting",
        "reminder_at": "2026-08-16T10:00:00",
    })

    response = await client.get("/api/v1/tasks/by-date?date=2026-08-15")
    assert response.status_code == 200
    tasks = response.json()
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Dentist"


@pytest.mark.asyncio
async def test_tasks_by_date_daily_recurrence(client):
    await client.post("/api/v1/tasks", json={
        "title": "Dishes",
        "recurrence": "daily",
    })

    response = await client.get("/api/v1/tasks/by-date?date=2026-08-15")
    assert response.status_code == 200
    tasks = response.json()
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Dishes"


@pytest.mark.asyncio
async def test_tasks_by_date_daily_shows_on_any_date(client):
    await client.post("/api/v1/tasks", json={
        "title": "Dishes",
        "recurrence": "daily",
    })

    for date in ["2026-08-15", "2026-08-20", "2026-12-25"]:
        response = await client.get(f"/api/v1/tasks/by-date?date={date}")
        tasks = response.json()
        assert len(tasks) == 1


@pytest.mark.asyncio
async def test_tasks_by_date_monthly_recurrence(client):
    await client.post("/api/v1/tasks", json={
        "title": "Pay rent",
        "recurrence": "monthly",
    })

    tasks_today = (await client.get("/api/v1/tasks")).json()
    # created_at comes back in UTC; tasks are matched on the local day
    created_utc = datetime.fromisoformat(tasks_today[0]["created_at"]).replace(tzinfo=UTC)
    created_day = created_utc.astimezone().day

    # October has 31 days, so any created day is a valid date
    response = await client.get(f"/api/v1/tasks/by-date?date=2026-10-{created_day:02d}")
    tasks = response.json()
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Pay rent"


@pytest.mark.asyncio
async def test_tasks_by_date_no_match(client):
    await client.post("/api/v1/tasks", json={
        "title": "Dentist",
        "reminder_at": "2026-08-15T14:00:00",
    })

    response = await client.get("/api/v1/tasks/by-date?date=2026-08-20")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_tasks_by_date_non_recurring_only_today(client):
    await client.post("/api/v1/tasks", json={"title": "Random task"})

    from datetime import date
    today = date.today().isoformat()

    response_today = await client.get(f"/api/v1/tasks/by-date?date={today}")
    assert len(response_today.json()) == 1

    response_other = await client.get("/api/v1/tasks/by-date?date=2026-12-25")
    assert len(response_other.json()) == 0


@pytest.mark.asyncio
async def test_tasks_by_date_mixed(client):
    await client.post("/api/v1/tasks", json={
        "title": "Dentist",
        "reminder_at": "2027-03-15T14:00:00",
    })
    await client.post("/api/v1/tasks", json={
        "title": "Dishes",
        "recurrence": "daily",
    })
    await client.post("/api/v1/tasks", json={
        "title": "Other task",
    })

    response = await client.get("/api/v1/tasks/by-date?date=2027-03-15")
    tasks = response.json()
    titles = [t["title"] for t in tasks]
    assert "Dishes" in titles
    assert "Other task" not in titles


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("zone", "created_utc"),
    [
        # Monday 1 June 2026 00:30 in London summer time is Sunday 23:30 UTC
        ("Europe/London", datetime(2026, 5, 31, 23, 30)),
        # Monday 1 June 2026 03:00 in Karachi is Sunday 22:00 UTC
        ("Asia/Karachi", datetime(2026, 5, 31, 22, 0)),
    ],
)
async def test_tasks_by_date_weekly_uses_local_weekday(client, server_zone, zone, created_utc):
    server_zone(zone)
    await _add_task("Bins", "weekly", created_utc)

    monday = (await client.get("/api/v1/tasks/by-date?date=2026-06-08")).json()
    sunday = (await client.get("/api/v1/tasks/by-date?date=2026-06-07")).json()
    assert [t["title"] for t in monday] == ["Bins"]
    assert sunday == []


@pytest.mark.asyncio
async def test_tasks_by_date_monthly_uses_local_day(client, server_zone):
    server_zone("Europe/London")
    # 1 June 2026 00:30 in London summer time is 31 May 23:30 UTC
    await _add_task("Pay rent", "monthly", datetime(2026, 5, 31, 23, 30))

    first = (await client.get("/api/v1/tasks/by-date?date=2026-07-01")).json()
    last = (await client.get("/api/v1/tasks/by-date?date=2026-07-31")).json()
    assert [t["title"] for t in first] == ["Pay rent"]
    assert last == []
