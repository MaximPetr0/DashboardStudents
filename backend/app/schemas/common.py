from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Body of business-error responses (404, 409, 400)."""

    detail: str
