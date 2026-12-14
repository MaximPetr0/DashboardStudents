from typing import Any, Generic, TypeVar

from pydantic import BaseModel
from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """Generic CRUD repository for SQLAlchemy models.

    Repositories only flush changes; committing the transaction is the
    responsibility of the service layer.
    """

    model: type[ModelType]

    async def get_by_id(self, db: AsyncSession, obj_id: int) -> ModelType | None:
        return await db.get(self.model, obj_id)

    async def get_by_id_for_update(self, db: AsyncSession, obj_id: int) -> ModelType | None:
        """Load the row with SELECT ... FOR UPDATE: concurrent transactions
        locking the same row wait until this one commits or rolls back."""
        query = select(self.model).where(self.model.id == obj_id).with_for_update()
        return await db.scalar(query)

    async def get_all(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
    ) -> list[ModelType]:
        return await self._paginate(db, select(self.model), skip, limit)

    async def create(
        self,
        db: AsyncSession,
        obj_in: BaseModel | dict[str, Any],
    ) -> ModelType:
        db_obj = self.model(**self._to_dict(obj_in))
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def update(
        self,
        db: AsyncSession,
        db_obj: ModelType,
        obj_in: BaseModel | dict[str, Any],
    ) -> ModelType:
        for field, value in self._to_dict(obj_in).items():
            setattr(db_obj, field, value)

        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def delete(self, db: AsyncSession, db_obj: ModelType) -> None:
        await db.delete(db_obj)
        await db.flush()

    async def _paginate(
        self,
        db: AsyncSession,
        query: Select[tuple[ModelType]],
        skip: int,
        limit: int,
    ) -> list[ModelType]:
        query = query.order_by(self.model.id).offset(skip).limit(limit)
        return list(await db.scalars(query))

    @staticmethod
    def _to_dict(obj_in: BaseModel | dict[str, Any]) -> dict[str, Any]:
        if isinstance(obj_in, BaseModel):
            return obj_in.model_dump(exclude_unset=True)
        return dict(obj_in)
