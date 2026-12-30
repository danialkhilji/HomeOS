from calendar import isleap
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.modules.calendar.birthday_models import Birthday
from app.modules.calendar.birthday_schemas import BirthdayCreate, UpcomingBirthdayResponse


async def get_all_birthdays(db: AsyncSession) -> list[Birthday]:
    result = await db.execute(select(Birthday).order_by(Birthday.month, Birthday.day))
    return list(result.scalars().all())


async def get_birthdays_by_date(db: AsyncSession, month: int, day: int) -> list[Birthday]:
    result = await db.execute(
        select(Birthday).where(Birthday.month == month, Birthday.day == day)
    )
    return list(result.scalars().all())


def birthday_in_year(year: int, month: int, day: int) -> date:
    """When a birthday falls in a given year; 29 February birthdays fall on the 28th in other years."""
    if (month, day) == (2, 29) and not isleap(year):
        return date(year, 2, 28)
    return date(year, month, day)


async def get_birthdays_on(db: AsyncSession, target: date) -> list[Birthday]:
    """Birthdays to show on a calendar day, including 29 February ones on the 28th in other years."""
    days = [target.day]
    if (target.month, target.day) == (2, 28) and not isleap(target.year):
        days.append(29)
    result = await db.execute(
        select(Birthday).where(Birthday.month == target.month, Birthday.day.in_(days))
    )
    return list(result.scalars().all())


async def get_upcoming_birthdays(db: AsyncSession, days: int = 7) -> list[UpcomingBirthdayResponse]:
    today = date.today()
    result = await db.execute(select(Birthday))
    all_birthdays = list(result.scalars().all())

    upcoming = []
    for bday in all_birthdays:
        try:
            this_year = birthday_in_year(today.year, bday.month, bday.day)
            if this_year < today:
                this_year = birthday_in_year(today.year + 1, bday.month, bday.day)
        except ValueError:
            continue  # an impossible date saved before dates were checked

        days_until = (this_year - today).days
        if 0 <= days_until <= days:
            upcoming.append(UpcomingBirthdayResponse(
                id=bday.id,
                name=bday.name,
                month=bday.month,
                day=bday.day,
                days_until=days_until,
            ))

    upcoming.sort(key=lambda b: b.days_until)
    return upcoming


async def create_birthday(db: AsyncSession, data: BirthdayCreate) -> Birthday:
    birthday = Birthday(name=data.name, month=data.month, day=data.day)
    db.add(birthday)
    await db.flush()
    await db.refresh(birthday)
    return birthday


async def delete_birthday(db: AsyncSession, birthday_id: int) -> None:
    result = await db.execute(select(Birthday).where(Birthday.id == birthday_id))
    birthday = result.scalar_one_or_none()
    if not birthday:
        raise NotFoundError("Birthday", birthday_id)
    await db.delete(birthday)
