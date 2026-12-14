from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.student import Student
from app.repositories.student import StudentRepository, student_repository
from app.schemas.student import StudentCreate, StudentUpdate

NAME_UNIQUE_INDEX = "uq_students_name_lower"


def _not_found(student_id: int) -> NotFoundError:
    return NotFoundError(f"Student with id {student_id} not found")


def _name_taken(name: str) -> ConflictError:
    return ConflictError(f"Student with name '{name}' already exists")


def _is_name_conflict(exc: IntegrityError) -> bool:
    return NAME_UNIQUE_INDEX in str(exc.orig)


class StudentService:
    """Business logic for students.

    Name uniqueness (case-insensitive) is enforced by the database index
    `uq_students_name_lower`; the service only translates its violation
    into a ConflictError. This is race-free, unlike a "check then insert".
    """

    def __init__(self, repo: StudentRepository = student_repository) -> None:
        self.repo = repo

    async def get_student(self, db: AsyncSession, student_id: int) -> Student:
        student = await self.repo.get_by_id(db, student_id)
        if student is None:
            raise _not_found(student_id)
        return student

    async def get_student_detail(self, db: AsyncSession, student_id: int) -> Student:
        student = await self.repo.get_with_schedules(db, student_id)
        if student is None:
            raise _not_found(student_id)
        return student

    async def list_students(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        active_only: bool = False,
    ) -> list[Student]:
        if active_only:
            return await self.repo.get_active(db, skip=skip, limit=limit)
        return await self.repo.get_all(db, skip=skip, limit=limit)

    async def create_student(self, db: AsyncSession, student_in: StudentCreate) -> Student:
        try:
            student = await self.repo.create(db, student_in)
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            if _is_name_conflict(exc):
                raise _name_taken(student_in.name) from exc
            raise
        return student

    async def update_student(
        self,
        db: AsyncSession,
        student_id: int,
        student_in: StudentUpdate,
    ) -> Student:
        student = await self.get_student(db, student_id)

        # Explicit nulls ({"name": null}) mean "don't change": both columns are NOT NULL
        update_data = student_in.model_dump(exclude_unset=True, exclude_none=True)
        if not update_data:
            return student

        try:
            student = await self.repo.update(db, student, update_data)
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            if _is_name_conflict(exc):
                raise _name_taken(update_data["name"]) from exc
            raise
        return student

    async def delete_student(self, db: AsyncSession, student_id: int) -> Student:
        student = await self.get_student(db, student_id)
        await self.repo.delete(db, student)
        await db.commit()
        return student


student_service = StudentService()
