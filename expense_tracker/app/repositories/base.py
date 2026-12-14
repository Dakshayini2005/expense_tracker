"""Shared repository behaviour."""

from sqlalchemy.orm import Session


class BaseRepository:
    """Holds the database session. Repositories never contain business rules."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def commit(self) -> None:
        """Commit the current database transaction."""
        self.session.commit()

    def rollback(self) -> None:
        """Roll back the current database transaction."""
        self.session.rollback()

    def refresh(self, instance: object) -> None:
        """Reload an instance's attributes from the database."""
        self.session.refresh(instance)
