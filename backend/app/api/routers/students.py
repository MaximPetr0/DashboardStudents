from typing import Annotated

from fastapi import APIRouter, Path, Query, Request, Response, status

from app.api.deps import DbSession, StudentServiceDep
from app.schemas.common import ErrorResponse
from app.schemas.student import (
    StudentCreate,
    StudentDetailResponse,
    StudentResponse,
    StudentUpdate,
)

router = APIRouter()

StudentId = Annotated[int, Path(gt=0, description="Student ID")]

NOT_FOUND = {status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "Student not found"}}
NAME_CONFLICT = {status.HTTP_409_CONFLICT: {"model": ErrorResponse, "description": "Name already taken"}}


@router.get(
    "",
    response_model=list[StudentResponse],
    summary="List students",
)
async def list_students(
    db: DbSession,
    service: StudentServiceDep,
    skip: Annotated[int, Query(ge=0, description="Number of records to skip")] = 0,
    limit: Annotated[int, Query(ge=1, le=100, description="Max records to return")] = 100,
    active_only: Annotated[bool, Query(description="Return only active students")] = False,
):
    """Students ordered by id, with offset pagination."""
    return await service.list_students(db, skip=skip, limit=limit, active_only=active_only)


@router.post(
    "",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create student",
    responses=NAME_CONFLICT,
)
async def create_student(
    student_in: StudentCreate,
    request: Request,
    response: Response,
    db: DbSession,
    service: StudentServiceDep,
):
    """Name must be unique, case-insensitive. Surrounding whitespace is trimmed."""
    student = await service.create_student(db, student_in)
    response.headers["Location"] = str(request.url_for("get_student", student_id=student.id))
    return student


@router.get(
    "/{student_id}",
    response_model=StudentDetailResponse,
    summary="Get student with schedules",
    responses=NOT_FOUND,
)
async def get_student(
    student_id: StudentId,
    db: DbSession,
    service: StudentServiceDep,
):
    """Student with schedules ordered by sort_order."""
    return await service.get_student_detail(db, student_id)


@router.patch(
    "/{student_id}",
    response_model=StudentResponse,
    summary="Update student",
    responses={**NOT_FOUND, **NAME_CONFLICT},
)
async def update_student(
    student_id: StudentId,
    student_in: StudentUpdate,
    db: DbSession,
    service: StudentServiceDep,
):
    """Partial update: only passed fields are changed, `null` values are ignored."""
    return await service.update_student(db, student_id, student_in)


@router.delete(
    "/{student_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete student",
    responses=NOT_FOUND,
)
async def delete_student(
    student_id: StudentId,
    db: DbSession,
    service: StudentServiceDep,
) -> None:
    """Deletes the student together with all their schedules."""
    await service.delete_student(db, student_id)
