"""Database access for users."""

from sqlalchemy import select

from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository):
    """Queries and writes for the ``users`` table."""

    def get(self, user_id: int) -> User | None:
        """Find a user by id."""
        return self.session.get(User, user_id)

    def get_by_username(self, username: str) -> User | None:
        """Find a user by (lowercase) username."""
        return self.session.scalar(select(User).where(User.username == username))

    def get_by_email(self, email: str) -> User | None:
        """Find a user by (lowercase) email."""
        return self.session.scalar(select(User).where(User.email == email))

    def add(self, user: User) -> User:
        """Stage a new user and assign its id."""
        self.session.add(user)
        self.session.flush()
        return user
