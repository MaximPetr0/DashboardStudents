from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.schedule import Schedule


class Student(Base):
    __tablename__ = "students"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    schedules: Mapped[list["Schedule"]] = relationship(
        back_populates="student",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="(Schedule.sort_order, Schedule.id)",
    )

    __table_args__ = (
        # Имя уникально без учёта регистра: "Иван" и "иван" — один студент
        Index("uq_students_name_lower", func.lower(name), unique=True),
    )
