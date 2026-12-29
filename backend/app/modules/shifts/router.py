from fastapi import APIRouter

from app.modules.shifts import service
from app.modules.shifts.schemas import ShiftScheduleResponse

router = APIRouter(prefix="/shifts", tags=["shifts"])


@router.get("", response_model=ShiftScheduleResponse)
async def shift_schedule():
    return await service.get_schedule()
