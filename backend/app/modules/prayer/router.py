from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.prayer import service
from app.modules.prayer.schemas import (
    CALCULATION_METHODS,
    CalculationMethod,
    PrayerSettingsSchema,
    PrayerTimesResponse,
)

router = APIRouter(prefix="/prayer-times", tags=["prayer"])


@router.get("", response_model=PrayerTimesResponse)
async def prayer_times(db: AsyncSession = Depends(get_db)):
    return await service.get_prayer_times(db)


@router.get("/settings", response_model=PrayerSettingsSchema)
async def get_prayer_settings(db: AsyncSession = Depends(get_db)):
    return await service.get_settings(db)


@router.put("/settings", response_model=PrayerSettingsSchema)
async def update_prayer_settings(data: PrayerSettingsSchema, db: AsyncSession = Depends(get_db)):
    return await service.update_settings(db, data)


@router.get("/methods", response_model=list[CalculationMethod])
async def calculation_methods():
    return [CalculationMethod(id=key, name=name) for key, name in CALCULATION_METHODS.items()]
