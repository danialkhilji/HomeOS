from datetime import date, datetime

from pydantic import BaseModel


class Shift(BaseModel):
    title: str
    # Local times as HH:MM; both None for an all-day entry
    start_time: str | None = None
    end_time: str | None = None
    all_day: bool = False
    # True for shifts that run past midnight, such as a night shift ending at 08:30
    ends_next_day: bool = False


class ShiftDay(BaseModel):
    date: date
    shifts: list[Shift]


class ShiftScheduleResponse(BaseModel):
    enabled: bool
    title: str | None = None
    # Today first, then the following days; shifts are listed on the day they start
    days: list[ShiftDay] = []
    # A shift that started before today and is still running, such as last night's shift
    ongoing: Shift | None = None
    updated_at: datetime | None = None
    # True when the latest fetch failed and the last good copy is shown
    stale: bool = False
    # True when the calendar has never loaded
    error: bool = False
