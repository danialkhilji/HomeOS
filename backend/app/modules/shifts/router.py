from fastapi import APIRouter

from app.modules.shifts import service
from app.modules.shifts.schemas import ShiftRotaResponse, ShiftScheduleResponse

router = APIRouter(prefix="/shifts", tags=["shifts"])


@router.get("", response_model=ShiftScheduleResponse)
async def shift_schedule(refresh: bool = False):
    # refresh=true fetches the calendar again now (pull-to-refresh), at most once a minute
    return await service.get_schedule(refresh=refresh)


@router.get("/rota", response_model=ShiftRotaResponse)
async def shift_rota():
    # Every shift from the start of this month to the end of the published rota
    return await service.get_rota()
