from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.schedule import Schedule
from app.models.student import Student
from app.repositories.schedule import ScheduleRepository, schedule_repository
from app.repositories.student import StudentRepository, student_repository
from app.schemas.schedule import ScheduleCreate, ScheduleUpdate

MINUTES_PER_DAY = 24 * 60
NULLABLE_FIELDS = {"notes"}
SLOT_FIELDS = {"day_of_week", "time_start", "duration_minutes"}


def _time_to_minutes(time_str: str) -> int:
    # Format is guaranteed by the schema (HH:MM, 00:00..23:59)
    hours, minutes = time_str.split(":")
    return int(hours) * 60 + int(minutes)


class ScheduleService:
    """Business logic for lesson schedules.

    The overlap check is "read then write", so it locks the student row
    (SELECT ... FOR UPDATE) first: concurrent requests for the same student
    are serialized and cannot both insert overlapping lessons.
    """

    def __init__(
        self,
        repo: ScheduleRepository = schedule_repository,
        student_repo: StudentRepository = student_repository,
    ) -> None:
        self.repo = repo
        self.student_repo = student_repo

    async def get_schedule(self, db: AsyncSession, schedule_id: int) -> Schedule:
        schedule = await self.repo.get_by_id(db, schedule_id)
        if schedule is None:
            raise NotFoundError(f"Schedule item with id {schedule_id} not found")
        return schedule

    async def list_schedules(
        self,
        db: AsyncSession,
        student_id: int | None = None,
        day_of_week: str | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Schedule]:
        if student_id is not None:
            await self._get_student(db, student_id)
            if day_of_week:
                return await self.repo.get_by_day(
                    db, day_of_week, student_id=student_id, skip=skip, limit=limit
                )
            return await self.repo.get_by_student_id(db, student_id, skip=skip, limit=limit)

        if day_of_week:
            return await self.repo.get_by_day(db, day_of_week, skip=skip, limit=limit)

        return await self.repo.get_all(db, skip=skip, limit=limit)

    async def create_schedule(
        self,
        db: AsyncSession,
        schedule_in: ScheduleCreate,
    ) -> Schedule:
        student = await self._get_student(db, schedule_in.student_id, lock=True)
        if not student.is_active:
            raise BusinessRuleError("Cannot add schedule for an inactive student")

        await self._ensure_valid_slot(
            db,
            student_id=student.id,
            day_of_week=schedule_in.day_of_week,
            time_start=schedule_in.time_start,
            duration_minutes=schedule_in.duration_minutes,
        )

        schedule = await self.repo.create(db, schedule_in)
        await db.commit()
        return schedule

    async def update_schedule(
        self,
        db: AsyncSession,
        schedule_id: int,
        schedule_in: ScheduleUpdate,
    ) -> Schedule:
        schedule = await self.get_schedule(db, schedule_id)

        # null means "don't change" for NOT NULL columns; only notes may be cleared
        update_data = {
            key: value
            for key, value in schedule_in.model_dump(exclude_unset=True).items()
            if value is not None or key in NULLABLE_FIELDS
        }
        if not update_data:
            return schedule

        if update_data.keys() & SLOT_FIELDS:
            await self._get_student(db, schedule.student_id, lock=True)
            await self._ensure_valid_slot(
                db,
                student_id=schedule.student_id,
                day_of_week=update_data.get("day_of_week", schedule.day_of_week),
                time_start=update_data.get("time_start", schedule.time_start),
                duration_minutes=update_data.get("duration_minutes", schedule.duration_minutes),
                exclude_id=schedule.id,
            )

        schedule = await self.repo.update(db, schedule, update_data)
        await db.commit()
        return schedule

    async def delete_schedule(self, db: AsyncSession, schedule_id: int) -> Schedule:
        schedule = await self.get_schedule(db, schedule_id)
        await self.repo.delete(db, schedule)
        await db.commit()
        return schedule

    async def _get_student(self, db: AsyncSession, student_id: int, *, lock: bool = False) -> Student:
        if lock:
            student = await self.student_repo.get_by_id_for_update(db, student_id)
        else:
            student = await self.student_repo.get_by_id(db, student_id)
        if student is None:
            raise NotFoundError(f"Student with id {student_id} not found")
        return student

    async def _ensure_valid_slot(
        self,
        db: AsyncSession,
        *,
        student_id: int,
        day_of_week: str,
        time_start: str,
        duration_minutes: int,
        exclude_id: int | None = None,
    ) -> None:
        new_start = _time_to_minutes(time_start)
        new_end = new_start + duration_minutes

        if new_end > MINUTES_PER_DAY:
            raise BusinessRuleError(
                f"Lesson starting at {time_start} ({duration_minutes} min) must end by 24:00"
            )

        for existing in await self.repo.get_by_day(db, day_of_week, student_id=student_id):
            if existing.id == exclude_id:
                continue
            exist_start = _time_to_minutes(existing.time_start)
            exist_end = exist_start + existing.duration_minutes
            if new_start < exist_end and exist_start < new_end:
                raise ConflictError(
                    f"Schedule conflict on {day_of_week}: overlaps with lesson "
                    f"starting at {existing.time_start} ({existing.duration_minutes} min)"
                )


schedule_service = ScheduleService()
