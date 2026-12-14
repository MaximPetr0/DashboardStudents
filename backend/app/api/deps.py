"""Shared FastAPI dependencies.

Services are injected via Depends so they can be replaced in tests with
`app.dependency_overrides[get_student_service] = ...`.
"""

from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.redis import get_redis
from app.db.session import get_db
from app.services.schedule import ScheduleService, schedule_service
from app.services.student import StudentService, student_service

DbSession = Annotated[AsyncSession, Depends(get_db)]
RedisDep = Annotated[Redis, Depends(get_redis)]


def get_student_service() -> StudentService:
    return student_service


def get_schedule_service() -> ScheduleService:
    return schedule_service


StudentServiceDep = Annotated[StudentService, Depends(get_student_service)]
ScheduleServiceDep = Annotated[ScheduleService, Depends(get_schedule_service)]
