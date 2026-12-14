"""Business rules for transactions."""

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models.category import Category
from app.models.transaction import Transaction
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionFilter, TransactionRepository
from app.schemas.transaction import (
    TransactionCreate,
    TransactionFilterParams,
    TransactionUpdate,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TransactionPage:
    """One page of transactions plus the overall match count."""

    items: Sequence[Transaction]
    total: int


def validate_category_matches_type(category: Category, transaction_type: str) -> None:
    """An income transaction needs an income category, and likewise for expenses."""
    if category.type != transaction_type:
        raise BusinessRuleError(
            f"Category '{category.name}' is an {category.type} category and cannot be used "
            f"for {transaction_type} transactions"
        )


def _plain(value: Any) -> Any:
    """Convert enum members to their plain string values for the database."""
    return value.value if isinstance(value, StrEnum) else value


class TransactionService:
    """Create, read, update, delete and search a user's transactions."""

    def __init__(self, transactions: TransactionRepository, categories: CategoryRepository) -> None:
        self._transactions = transactions
        self._categories = categories

    def _valid_category(self, user_id: int, category_id: int, transaction_type: str) -> Category:
        category = self._categories.get_for_user(user_id, category_id)
        if category is None:
            raise NotFoundError("Category not found")
        validate_category_matches_type(category, transaction_type)
        return category

    def create(self, user_id: int, data: TransactionCreate) -> Transaction:
        """Record a new transaction."""
        self._valid_category(user_id, data.category_id, data.transaction_type.value)

        transaction = self._transactions.add(
            Transaction(
                user_id=user_id,
                category_id=data.category_id,
                amount=data.amount,
                transaction_type=data.transaction_type.value,
                description=data.description,
                transaction_date=data.transaction_date,
                payment_method=data.payment_method.value,
            )
        )
        self._transactions.commit()
        logger.info("Transaction created (id=%s)", transaction.id)
        return transaction

    def get(self, user_id: int, transaction_id: int) -> Transaction:
        """Return one of the user's transactions or raise NotFoundError."""
        transaction = self._transactions.get_for_user(user_id, transaction_id)
        if transaction is None:
            raise NotFoundError("Transaction not found")
        return transaction

    def list_transactions(self, user_id: int, params: TransactionFilterParams) -> TransactionPage:
        """Return a filtered, sorted, paginated list of transactions."""
        filters = TransactionFilter(
            start_date=params.start_date,
            end_date=params.end_date,
            category_id=params.category_id,
            transaction_type=params.transaction_type.value if params.transaction_type else None,
            payment_method=params.payment_method.value if params.payment_method else None,
            search=params.search.strip() if params.search else None,
        )
        items, total = self._transactions.list_page(
            user_id,
            filters,
            sort_field=params.sort_by.value,
            descending=params.order.value == "desc",
            offset=(params.page - 1) * params.page_size,
            limit=params.page_size,
        )
        return TransactionPage(items=items, total=total)

    def update(self, user_id: int, transaction_id: int, data: TransactionUpdate) -> Transaction:
        """Change the supplied fields of a transaction."""
        transaction = self.get(user_id, transaction_id)
        changes = {key: _plain(value) for key, value in data.model_dump(exclude_unset=True).items()}

        new_category_id = changes.get("category_id", transaction.category_id)
        new_type = changes.get("transaction_type", transaction.transaction_type)
        self._valid_category(user_id, new_category_id, new_type)

        for field_name, value in changes.items():
            setattr(transaction, field_name, value)

        self._transactions.commit()
        self._transactions.refresh(transaction)
        logger.info("Transaction updated (id=%s)", transaction.id)
        return transaction

    def delete(self, user_id: int, transaction_id: int) -> None:
        """Delete a transaction."""
        transaction = self.get(user_id, transaction_id)
        self._transactions.delete(transaction)
        self._transactions.commit()
        logger.info("Transaction deleted (id=%s)", transaction_id)
