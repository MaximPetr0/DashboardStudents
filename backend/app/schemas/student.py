from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.schedule import ScheduleResponse


class StudentBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=100, description="Full name of student")
    is_active: bool = Field(True, description="Whether student is actively taking lessons")


class StudentCreate(StudentBase):
    # Unknown fields are rejected (422) instead of silently ignored
    model_config = ConfigDict(extra="forbid")


class StudentUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str | None = Field(None, min_length=1, max_length=100)
    is_active: bool | None = None


class StudentResponse(StudentBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StudentDetailResponse(StudentResponse):
    schedules: list[ScheduleResponse] = []
