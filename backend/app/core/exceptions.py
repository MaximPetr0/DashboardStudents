"""Domain exceptions raised by the service layer.

They know nothing about HTTP; the API layer maps them to responses
(see app/api/exception_handlers.py).
"""


class AppError(Exception):
    """Base class for all business errors."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(AppError):
    """Requested entity does not exist."""


class ConflictError(AppError):
    """Operation conflicts with existing data (duplicate, overlapping time)."""


class BusinessRuleError(AppError):
    """Operation violates a business rule (e.g. inactive student)."""
