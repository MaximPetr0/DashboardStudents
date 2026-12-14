from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


class DayOfWeek(StrEnum):
    MON = "MON"
    TUE = "TUE"
    WED = "WED"
    THU = "THU"
    FRI = "FRI"
    SAT = "SAT"
    SUN = "SUN"


def _upper(value: object) -> object:
    return value.upper() if isinstance(value, str) else value


# Accepts "mon", "Mon", "MON" — stored as "MON"
Day = Annotated[DayOfWeek, BeforeValidator(_upper)]

# 00:00 .. 23:59
TimeHHMM = Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$", examples=["14:00"])]

# Matches Numeric(10, 2) in the DB, so no overflow / silent rounding
Price = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2, examples=["1500.00"])]

DurationMinutes = Annotated[int, Field(ge=1, le=1440, description="Duration in minutes")]

# Fits PostgreSQL INTEGER
SortOrder = Annotated[int, Field(ge=0, le=2_147_483_647, description="Sort order")]

Notes = Annotated[str, Field(max_length=255, description="Additional notes")]


class ScheduleBase(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    day_of_week: Day
    time_start: TimeHHMM
    duration_minutes: DurationMinutes = 60
    price: Price
    notes: Notes | None = None
    sort_order: SortOrder = 0


class ScheduleCreate(ScheduleBase):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    student_id: int = Field(..., gt=0, description="ID of the student")


class ScheduleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, use_enum_values=True)

    day_of_week: Day | None = None
    time_start: TimeHHMM | None = None
    duration_minutes: DurationMinutes | None = None
    price: Price | None = None
    notes: Notes | None = None
    sort_order: SortOrder | None = None


class ScheduleResponse(ScheduleBase):
    id: int
    student_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
