from app.repositories.base import BaseRepository
from app.repositories.schedule import ScheduleRepository, schedule_repository
from app.repositories.student import StudentRepository, student_repository

__all__ = [
    "BaseRepository",
    "ScheduleRepository",
    "StudentRepository",
    "schedule_repository",
    "student_repository",
]
