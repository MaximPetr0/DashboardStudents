from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.schedule import Schedule
from app.repositories.base import BaseRepository


class ScheduleRepository(BaseRepository[Schedule]):
    model = Schedule

    async def get_by_student_id(
        self,
        db: AsyncSession,
        student_id: int,
        skip: int = 0,
        limit: int | None = None,
    ) -> list[Schedule]:
        query = (
            select(Schedule)
            .where(Schedule.student_id == student_id)
            .order_by(Schedule.sort_order, Schedule.time_start, Schedule.id)
        )
        return await self._fetch(db, query, skip, limit)

    async def get_by_day(
        self,
        db: AsyncSession,
        day_of_week: str,
        student_id: int | None = None,
        skip: int = 0,
        limit: int | None = None,
    ) -> list[Schedule]:
        """day_of_week is expected to be already normalized (e.g. "MON").
        limit=None returns all rows (used by the overlap check)."""
        query = select(Schedule).where(Schedule.day_of_week == day_of_week)
        if student_id is not None:
            query = query.where(Schedule.student_id == student_id)
        query = query.order_by(Schedule.time_start, Schedule.id)
        return await self._fetch(db, query, skip, limit)

    @staticmethod
    async def _fetch(
        db: AsyncSession,
        query: Select[tuple[Schedule]],
        skip: int,
        limit: int | None,
    ) -> list[Schedule]:
        if skip:
            query = query.offset(skip)
        if limit is not None:
            query = query.limit(limit)
        return list(await db.scalars(query))


schedule_repository = ScheduleRepository()
