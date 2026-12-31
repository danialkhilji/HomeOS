from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

# Worked out from the shift name, for colours: e.g. "Night 2 shift" -> night, "AL" -> leave
ShiftKind = Literal["early", "day", "late", "night", "leave", "other"]


class Shift(BaseModel):
    title: str
    # Local times as HH:MM; both None for an all-day entry
    start_time: str | None = None
    end_time: str | None = None
    all_day: bool = False
    # True for shifts that run past midnight, such as a night shift ending at 08:30
    ends_next_day: bool = False
    kind: ShiftKind = "other"
    # Up to 4 characters for chips, e.g. "Late 1 shift" -> "L1"
    short: str = ""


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
    # True when the calendar has never loaded, or can't be read
    error: bool = False


class ShiftRotaResponse(BaseModel):
    enabled: bool
    title: str | None = None
    # First day covered: the start of the current month
    start: date | None = None
    # Last day with a published shift
    end: date | None = None
    # Only days that have shifts, in date order
    days: list[ShiftDay] = []
    # The Saturday of the next weekend with no shifts, within the published rota
    next_weekend_off: date | None = None
    next_leave: date | None = None
    updated_at: datetime | None = None
    stale: bool = False
    error: bool = False
