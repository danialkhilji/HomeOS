from datetime import datetime

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.modules.tasks.models import Task

logger = get_logger(__name__)


async def reset_recurring_tasks(db: AsyncSession) -> None:
    # The scheduler runs this at 00:01 local time (TZ), so check the local date: in UTC it
    # can still be Sunday or the last day of the month, and the reset would be skipped
    now = datetime.now()
    weekday = now.weekday()
    day_of_month = now.day

    daily_result = await db.execute(
        select(Task).where(
            and_(Task.recurrence == "daily", Task.is_completed == True)
        )
    )
    daily_tasks = list(daily_result.scalars().all())

    weekly_tasks = []
    if weekday == 0:
        weekly_result = await db.execute(
            select(Task).where(
                and_(Task.recurrence == "weekly", Task.is_completed == True)
            )
        )
        weekly_tasks = list(weekly_result.scalars().all())

    monthly_tasks = []
    if day_of_month == 1:
        monthly_result = await db.execute(
            select(Task).where(
                and_(Task.recurrence == "monthly", Task.is_completed == True)
            )
        )
        monthly_tasks = list(monthly_result.scalars().all())

    all_tasks = daily_tasks + weekly_tasks + monthly_tasks

    for task in all_tasks:
        task.is_completed = False
        task.completed_at = None

    await db.flush()

    if all_tasks:
        logger.info(
            "Recurring task reset: %d daily, %d weekly, %d monthly",
            len(daily_tasks), len(weekly_tasks), len(monthly_tasks),
        )
    else:
        logger.info("Recurring task reset: no tasks to reset")
