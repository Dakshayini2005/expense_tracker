"""Database access for categories."""

from collections.abc import Sequence

from sqlalchemy import func, select

from app.models.category import Category
from app.repositories.base import BaseRepository


class CategoryRepository(BaseRepository):
    """Queries and writes for the ``categories`` table."""

    def list_for_user(self, user_id: int, category_type: str | None = None) -> Sequence[Category]:
        """List a user's categories, optionally only income or expense ones."""
        statement = select(Category).where(Category.user_id == user_id)
        if category_type is not None:
            statement = statement.where(Category.type == category_type)
        statement = statement.order_by(Category.type, func.lower(Category.name))
        return self.session.scalars(statement).all()

    def get_for_user(self, user_id: int, category_id: int) -> Category | None:
        """Find a category only if it belongs to the user."""
        return self.session.scalar(
            select(Category).where(Category.id == category_id, Category.user_id == user_id)
        )

    def find_by_name(self, user_id: int, name: str, category_type: str) -> Category | None:
        """Case-insensitive lookup of a category by name and type."""
        return self.session.scalar(
            select(Category).where(
                Category.user_id == user_id,
                Category.type == category_type,
                func.lower(Category.name) == name.lower(),
            )
        )

    def add(self, category: Category) -> Category:
        """Stage a new category and assign its id."""
        self.session.add(category)
        self.session.flush()
        return category

    def add_many(self, categories: Sequence[Category]) -> None:
        """Stage several categories at once."""
        self.session.add_all(categories)
        self.session.flush()

    def delete(self, category: Category) -> None:
        """Stage the deletion of a category."""
        self.session.delete(category)
        self.session.flush()
