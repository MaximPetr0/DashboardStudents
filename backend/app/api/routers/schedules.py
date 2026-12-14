from typing import Annotated

from fastapi import APIRouter, Path, Query, Request, Response, status

from app.api.deps import DbSession, ScheduleServiceDep
from app.schemas.common import ErrorResponse
from app.schemas.schedule import (
    Day,
    ScheduleCreate,
    ScheduleResponse,
    ScheduleUpdate,
)

router = APIRouter()

ScheduleId = Annotated[int, Path(gt=0, description="Schedule item ID")]


def _error(description: str) -> dict:
    return {"model": ErrorResponse, "description": description}


@router.get(
    "",
    response_model=list[ScheduleResponse],
    summary="List schedule items",
    responses={status.HTTP_404_NOT_FOUND: _error("Student not found")},
)
async def list_schedules(
    db: DbSession,
    service: ScheduleServiceDep,
    student_id: Annotated[int | None, Query(gt=0, description="Filter by student ID")] = None,
    day_of_week: Annotated[Day | None, Query(description="Filter by day of week, e.g. MON")] = None,
    skip: Annotated[int, Query(ge=0, description="Number of records to skip")] = 0,
    limit: Annotated[int, Query(ge=1, le=100, description="Max records to return")] = 100,
):
    """Filters can be combined. Without filters, items are ordered by id."""
    return await service.list_schedules(
        db,
        student_id=student_id,
        day_of_week=day_of_week,
        skip=skip,
        limit=limit,
    )


@router.post(
    "",
    response_model=ScheduleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create schedule item",
    responses={
        status.HTTP_400_BAD_REQUEST: _error("Inactive student or lesson ends after midnight"),
        status.HTTP_404_NOT_FOUND: _error("Student not found"),
        status.HTTP_409_CONFLICT: _error("Overlaps with another lesson of the student"),
    },
)
async def create_schedule(
    schedule_in: ScheduleCreate,
    request: Request,
    response: Response,
    db: DbSession,
    service: ScheduleServiceDep,
):
    """The lesson must not overlap other lessons of the same student on that day."""
    schedule = await service.create_schedule(db, schedule_in)
    response.headers["Location"] = str(request.url_for("get_schedule", schedule_id=schedule.id))
    return schedule


@router.get(
    "/{schedule_id}",
    response_model=ScheduleResponse,
    summary="Get schedule item",
    responses={status.HTTP_404_NOT_FOUND: _error("Schedule item not found")},
)
async def get_schedule(
    schedule_id: ScheduleId,
    db: DbSession,
    service: ScheduleServiceDep,
):
    return await service.get_schedule(db, schedule_id)


@router.patch(
    "/{schedule_id}",
    response_model=ScheduleResponse,
    summary="Update schedule item",
    responses={
        status.HTTP_400_BAD_REQUEST: _error("Lesson ends after midnight"),
        status.HTTP_404_NOT_FOUND: _error("Schedule item not found"),
        status.HTTP_409_CONFLICT: _error("Overlaps with another lesson of the student"),
    },
)
async def update_schedule(
    schedule_id: ScheduleId,
    schedule_in: ScheduleUpdate,
    db: DbSession,
    service: ScheduleServiceDep,
):
    """Partial update. `null` is ignored, except for `notes` where it clears the value."""
    return await service.update_schedule(db, schedule_id, schedule_in)


@router.delete(
    "/{schedule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete schedule item",
    responses={status.HTTP_404_NOT_FOUND: _error("Schedule item not found")},
)
async def delete_schedule(
    schedule_id: ScheduleId,
    db: DbSession,
    service: ScheduleServiceDep,
) -> None:
    await service.delete_schedule(db, schedule_id)
