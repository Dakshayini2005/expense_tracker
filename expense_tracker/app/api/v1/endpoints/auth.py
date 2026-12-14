"""Authentication endpoints."""

from fastapi import APIRouter, status

from app.api.v1.deps import AuthServiceDep, CurrentUser
from app.schemas.auth import LoginRequest, Token
from app.schemas.common import ErrorResponse
from app.schemas.user import UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse}},
)
def register(data: UserCreate, service: AuthServiceDep):
    """Create an account. Default categories are created automatically."""
    return service.register(data)


@router.post("/login", response_model=Token, responses={401: {"model": ErrorResponse}})
def login(data: LoginRequest, service: AuthServiceDep):
    """Exchange a username (or email) and password for an access token."""
    return service.login(data)


@router.get("/me", response_model=UserRead, responses={401: {"model": ErrorResponse}})
def read_current_user(current_user: CurrentUser):
    """Return the logged-in user's profile."""
    return current_user
