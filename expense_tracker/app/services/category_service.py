"""Business rules for categories."""

import logging
from collections.abc import Sequence

from sqlalchemy.exc import IntegrityError

from app.core.exceptions import CategoryInUseError, ConflictError, NotFoundError
from app.models.category import Category
from app.models.enums import TransactionType
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.category import CategoryCreate, CategoryUpdate

logger = logging.getLogger(__name__)


class CategoryService:
    """Create, edit, list and delete a user's categories."""

    def __init__(self, categories: CategoryRepository, transactions: TransactionRepository) -> None:
        self._categories = categories
        self._transactions = transactions

    def list_categories(
        self, user_id: int, category_type: TransactionType | None = None
    ) -> Sequence[Category]:
        """List categories, optionally filtered by type."""
        return self._categories.list_for_user(
            user_id, category_type.value if category_type else None
        )

    def get_category(self, user_id: int, category_id: int) -> Category:
        """Return one of the user's categories or raise NotFoundError."""
        category = self._categories.get_for_user(user_id, category_id)
        if category is None:
            raise NotFoundError("Category not found")
        return category

    def create_category(self, user_id: int, data: CategoryCreate) -> Category:
        """Create a custom category; names are unique per user and type."""
        if self._categories.find_by_name(user_id, data.name, data.type.value):
            raise ConflictError(f"A {data.type.value} category named '{data.name}' already exists")

        try:
            category = self._categories.add(
                Category(
                    user_id=user_id,
                    name=data.name,
                    type=data.type.value,
                    description=data.description,
                )
            )
            self._categories.commit()
        except IntegrityError as exc:
            self._categories.rollback()
            raise ConflictError(
                f"A {data.type.value} category named '{data.name}' already exists"
            ) from exc

        logger.info("Category created (id=%s)", category.id)
        return category

    def update_category(self, user_id: int, category_id: int, data: CategoryUpdate) -> Category:
        """Rename a category or change its description."""
        category = self.get_category(user_id, category_id)

        renamed = data.name is not None and data.name.lower() != category.name.lower()
        if renamed and self._categories.find_by_name(user_id, data.name, category.type):
            raise ConflictError(f"A {category.type} category named '{data.name}' already exists")
        if data.name is not None:
            category.name = data.name
        if "description" in data.model_fields_set:
            category.description = data.description

        try:
            self._categories.commit()
        except IntegrityError as exc:
            self._categories.rollback()
            raise ConflictError("A category with that name already exists") from exc
        return category

    def delete_category(self, user_id: int, category_id: int) -> None:
        """Delete a category unless transactions still use it."""
        category = self.get_category(user_id, category_id)

        used_by = self._transactions.count_for_category(user_id, category_id)
        if used_by:
            raise CategoryInUseError(
                f"Category '{category.name}' is used by {used_by} transaction(s) and cannot be "
                "deleted. Re-assign or delete those transactions first.",
                details={"transaction_count": used_by},
            )

        self._categories.delete(category)
        self._categories.commit()
        logger.info("Category deleted (id=%s)", category_id)
