from sqlalchemy import Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class PrayerSettings(Base):
    __tablename__ = "prayer_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    # None means Auto: AlAdhan picks the nearest calculation authority for the location
    method: Mapped[int | None] = mapped_column(Integer, nullable=True)
    school: Mapped[int] = mapped_column(Integer, nullable=False)
    fajr_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    dhuhr_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    asr_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    maghrib_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    isha_offset: Mapped[int] = mapped_column(Integer, nullable=False)
