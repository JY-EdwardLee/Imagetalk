from fastapi import HTTPException, APIRouter, Depends

from repository.schedule import ScheduleRepository
from schema.response import ScheduleResponse

router = APIRouter(prefix="/schedules")


@router.get("/{schedule_id}")
def get_schedule_handler(
        schedule_id: int,
        schedule_repo: ScheduleRepository = Depends(ScheduleRepository),
) -> ScheduleResponse:
    schedule = schedule_repo.get_schedule_by_schedule_id(schedule_id)
    if schedule:
        return ScheduleResponse.model_validate(schedule)
    raise HTTPException(status_code=404, detail="Schedule Not Found")

