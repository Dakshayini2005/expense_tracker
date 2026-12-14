"""Shared FastAPI dependencies: database session, services and the current user."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AuthenticationError
from app.models.user import User
from app.repositories.budget_repository import BudgetRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository
from app.repositories.user_repository import UserRepository
from app.services.analytics_service import AnalyticsService
from app.services.auth_service import AuthService
from app.services.budget_service import BudgetService
from app.services.category_service import CategoryService
from app.services.report_service import ReportService
from app.services.transaction_service import TransactionService

# auto_error=False so a missing header becomes our standard 401 error response.
bearer_scheme = HTTPBearer(auto_error=False, description="Paste the access_token from /auth/login")

DbSession = Annotated[Session, Depends(get_db)]


def get_auth_service(db: DbSession) -> AuthService:
    """Build an AuthService bound to this request's session."""
    return AuthService(UserRepository(db), CategoryRepository(db))


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    auth_service: AuthServiceDep,
) -> User:
    """Resolve the bearer token to a user, or fail with 401."""
    if credentials is None:
        raise AuthenticationError("Not authenticated")
    return auth_service.authenticate_token(credentials.credentials)


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_category_service(db: DbSession) -> CategoryService:
    """Build a CategoryService bound to this request's session."""
    return CategoryService(CategoryRepository(db), TransactionRepository(db))


def get_transaction_service(db: DbSession) -> TransactionService:
    """Build a TransactionService bound to this request's session."""
    return TransactionService(TransactionRepository(db), CategoryRepository(db))


def get_budget_service(db: DbSession) -> BudgetService:
    """Build a BudgetService bound to this request's session."""
    return BudgetService(BudgetRepository(db), CategoryRepository(db), TransactionRepository(db))


def get_analytics_service(db: DbSession) -> AnalyticsService:
    """Build an AnalyticsService bound to this request's session."""
    return AnalyticsService(TransactionRepository(db))


def get_report_service(db: DbSession) -> ReportService:
    """Build a ReportService bound to this request's session."""
    return ReportService(TransactionRepository(db))


CategoryServiceDep = Annotated[CategoryService, Depends(get_category_service)]
TransactionServiceDep = Annotated[TransactionService, Depends(get_transaction_service)]
BudgetServiceDep = Annotated[BudgetService, Depends(get_budget_service)]
AnalyticsServiceDep = Annotated[AnalyticsService, Depends(get_analytics_service)]
ReportServiceDep = Annotated[ReportService, Depends(get_report_service)]
