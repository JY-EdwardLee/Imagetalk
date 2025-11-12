from fastapi import HTTPException, APIRouter, Depends

from repository.schedule import ScheduleRepository
from schema.response import ScheduleResponse, ScheduleWithAttendeesResponse

router = APIRouter(prefix="/schedules")


@router.get("/{schedule_id}")
async def get_schedule_handler(
        schedule_id: int,
        schedule_repo: ScheduleRepository = Depends(ScheduleRepository),
) -> ScheduleResponse:
    schedule = await schedule_repo.get_schedule_by_schedule_id(schedule_id)
    if schedule:
        return ScheduleResponse.model_validate(schedule)
    raise HTTPException(status_code=404, detail="Schedule Not Found")

@router.get("/{schedule_id}/users")
async def get_schedule_with_attendees_handler(
    schedule_id: int,
    schedule_repo: ScheduleRepository = Depends(ScheduleRepository),
) -> ScheduleWithAttendeesResponse:
    schedule = await schedule_repo.get_schedule_attendees_by_schedule_id(schedule_id)
    if schedule:
        return ScheduleWithAttendeesResponse.model_validate(schedule)
    raise HTTPException(status_code=404, detail="Schedule Not Found")
