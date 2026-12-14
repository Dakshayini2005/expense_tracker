"""Schemas shared across the API."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response model for the health-check endpoint."""

    status: str
    environment: str
    database: str


class ErrorBody(BaseModel):
    """Inner part of the standard error response."""

    code: str
    message: str
    details: list[dict[str, str]] | dict[str, int] | None = None


class ErrorResponse(BaseModel):
    """Standard error response returned for every failure."""

    error: ErrorBody


class Page[T](BaseModel):
    """A page of results plus the information needed to request the next one."""

    items: list[T]
    total: int
    page: int
    page_size: int
