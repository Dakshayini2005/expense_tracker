"""Application exceptions.

Services raise these; one central handler (see ``error_handlers.py``) converts
them into consistent JSON error responses.
"""

from typing import Any


class AppError(Exception):
    """Base class for all expected, user-facing errors."""

    status_code: int = 400
    code: str = "APP_ERROR"

    def __init__(self, message: str, *, details: Any = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class BusinessRuleError(AppError):
    """A request is well-formed but breaks a business rule."""

    status_code = 400
    code = "BUSINESS_RULE_VIOLATION"


class AuthenticationError(AppError):
    """Missing, invalid or expired credentials."""

    status_code = 401
    code = "AUTHENTICATION_FAILED"


class NotFoundError(AppError):
    """The requested resource does not exist (or belongs to someone else)."""

    status_code = 404
    code = "NOT_FOUND"


class ConflictError(AppError):
    """The request conflicts with the current state of a resource."""

    status_code = 409
    code = "CONFLICT"


class CategoryInUseError(ConflictError):
    """A category cannot be deleted because transactions reference it."""

    code = "CATEGORY_IN_USE"


class DuplicateUserError(ConflictError):
    """Username or email is already registered."""

    code = "USER_ALREADY_EXISTS"
