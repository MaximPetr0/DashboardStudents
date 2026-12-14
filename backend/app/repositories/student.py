from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.student import Student
from app.repositories.base import BaseRepository


class StudentRepository(BaseRepository[Student]):
    model = Student

    async def get_by_name(self, db: AsyncSession, name: str) -> Student | None:
        """Case-insensitive lookup, matches the unique index on lower(name)."""
        query = select(Student).where(func.lower(Student.name) == name.lower())
        return await db.scalar(query)

    async def get_with_schedules(self, db: AsyncSession, student_id: int) -> Student | None:
        query = (
            select(Student)
            .options(selectinload(Student.schedules))
            .where(Student.id == student_id)
        )
        return await db.scalar(query)

    async def get_active(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Student]:
        query = select(Student).where(Student.is_active.is_(True))
        return await self._paginate(db, query, skip, limit)


student_repository = StudentRepository()
