"""Registration, login and token authentication."""

import logging

from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.core.constants import DEFAULT_EXPENSE_CATEGORIES, DEFAULT_INCOME_CATEGORIES
from app.core.exceptions import AuthenticationError, DuplicateUserError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.models.category import Category
from app.models.enums import TransactionType
from app.models.user import User
from app.repositories.category_repository import CategoryRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, Token
from app.schemas.user import UserCreate

logger = logging.getLogger(__name__)

# Verified against when the user does not exist, so login takes similar time either way.
_DUMMY_HASH = hash_password("not-a-real-password-1")


def build_default_categories(user_id: int) -> list[Category]:
    """Create the default income and expense categories for a new user."""
    expense = [
        Category(user_id=user_id, name=name, type=TransactionType.EXPENSE.value)
        for name in DEFAULT_EXPENSE_CATEGORIES
    ]
    income = [
        Category(user_id=user_id, name=name, type=TransactionType.INCOME.value)
        for name in DEFAULT_INCOME_CATEGORIES
    ]
    return expense + income


class AuthService:
    """Business rules for accounts and authentication."""

    def __init__(self, users: UserRepository, categories: CategoryRepository) -> None:
        self._users = users
        self._categories = categories

    def register(self, data: UserCreate) -> User:
        """Create a user and seed their default categories in one database transaction."""
        if self._users.get_by_username(data.username):
            raise DuplicateUserError("Username is already taken")
        if self._users.get_by_email(data.email):
            raise DuplicateUserError("Email is already registered")

        try:
            user = self._users.add(
                User(
                    username=data.username,
                    email=data.email,
                    password_hash=hash_password(data.password),
                )
            )
            self._categories.add_many(build_default_categories(user.id))
            self._users.commit()
        except IntegrityError as exc:  # two simultaneous registrations with the same name
            self._users.rollback()
            raise DuplicateUserError("Username or email is already registered") from exc

        logger.info("User registered (id=%s)", user.id)
        return user

    def login(self, data: LoginRequest) -> Token:
        """Verify credentials and issue an access token."""
        identifier = data.username.strip().lower()
        user = (
            self._users.get_by_email(identifier)
            if "@" in identifier
            else self._users.get_by_username(identifier)
        )

        password_ok = verify_password(data.password, user.password_hash if user else _DUMMY_HASH)
        if user is None or not password_ok:
            logger.warning("Failed login attempt")
            raise AuthenticationError("Incorrect username or password")

        settings = get_settings()
        logger.info("User logged in (id=%s)", user.id)
        return Token(
            access_token=create_access_token(user.id),
            expires_in=settings.access_token_expire_minutes * 60,
        )

    def authenticate_token(self, token: str) -> User:
        """Return the user a valid token belongs to."""
        subject = decode_access_token(token)
        try:
            user_id = int(subject)
        except ValueError as exc:
            raise AuthenticationError("Invalid or expired token") from exc

        user = self._users.get(user_id)
        if user is None:
            raise AuthenticationError("Invalid or expired token")
        return user
