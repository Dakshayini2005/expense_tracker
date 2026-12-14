"""Database access for transactions."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import NamedTuple

from sqlalchemy import Select, func, select

from app.models.category import Category
from app.models.transaction import Transaction
from app.repositories.base import BaseRepository


@dataclass(frozen=True)
class TransactionFilter:
    """Filters understood by the transaction queries."""

    start_date: date | None = None
    end_date: date | None = None
    category_id: int | None = None
    transaction_type: str | None = None
    payment_method: str | None = None
    search: str | None = None


class TransactionRow(NamedTuple):
    """A lightweight, read-only view of a transaction used for analytics and reports."""

    id: int
    transaction_date: date
    amount: Decimal
    transaction_type: str
    category_id: int
    category_name: str
    description: str
    payment_method: str


SORT_COLUMNS = {
    "transaction_date": Transaction.transaction_date,
    "amount": Transaction.amount,
    "created_at": Transaction.created_at,
}


def _escape_like(term: str) -> str:
    """Escape SQL LIKE wildcards so user input is matched literally."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _apply_filters(statement: Select, user_id: int, filters: TransactionFilter) -> Select:
    """Add WHERE clauses for the user and every filter that is set."""
    statement = statement.where(Transaction.user_id == user_id)
    if filters.start_date is not None:
        statement = statement.where(Transaction.transaction_date >= filters.start_date)
    if filters.end_date is not None:
        statement = statement.where(Transaction.transaction_date <= filters.end_date)
    if filters.category_id is not None:
        statement = statement.where(Transaction.category_id == filters.category_id)
    if filters.transaction_type is not None:
        statement = statement.where(Transaction.transaction_type == filters.transaction_type)
    if filters.payment_method is not None:
        statement = statement.where(Transaction.payment_method == filters.payment_method)
    if filters.search:
        pattern = f"%{_escape_like(filters.search)}%"
        statement = statement.where(Transaction.description.ilike(pattern, escape="\\"))
    return statement


class TransactionRepository(BaseRepository):
    """Queries and writes for the ``transactions`` table."""

    def add(self, transaction: Transaction) -> Transaction:
        """Stage a new transaction and assign its id."""
        self.session.add(transaction)
        self.session.flush()
        return transaction

    def get_for_user(self, user_id: int, transaction_id: int) -> Transaction | None:
        """Find a transaction only if it belongs to the user."""
        return self.session.scalar(
            select(Transaction).where(
                Transaction.id == transaction_id, Transaction.user_id == user_id
            )
        )

    def delete(self, transaction: Transaction) -> None:
        """Stage the deletion of a transaction."""
        self.session.delete(transaction)
        self.session.flush()

    def list_page(
        self,
        user_id: int,
        filters: TransactionFilter,
        *,
        sort_field: str,
        descending: bool,
        offset: int,
        limit: int,
    ) -> tuple[Sequence[Transaction], int]:
        """Return one page of transactions and the total number of matches."""
        total = self.session.scalar(
            _apply_filters(select(func.count(Transaction.id)), user_id, filters)
        )
        column = SORT_COLUMNS[sort_field]
        order = (column.desc(), Transaction.id.desc()) if descending else (column, Transaction.id)
        statement = (
            _apply_filters(select(Transaction), user_id, filters)
            .order_by(*order)
            .offset(offset)
            .limit(limit)
        )
        return self.session.scalars(statement).unique().all(), int(total or 0)

    def count_for_category(self, user_id: int, category_id: int) -> int:
        """Count the transactions that use a category."""
        total = self.session.scalar(
            select(func.count(Transaction.id)).where(
                Transaction.user_id == user_id, Transaction.category_id == category_id
            )
        )
        return int(total or 0)

    def list_rows(
        self, user_id: int, start_date: date | None = None, end_date: date | None = None
    ) -> list[TransactionRow]:
        """Return plain rows for a period (all time when the dates are None).

        Money is summed in Python with Decimal, never with SQL SUM, so results are
        exact on SQLite as well as PostgreSQL.
        """
        statement = (
            select(
                Transaction.id,
                Transaction.transaction_date,
                Transaction.amount,
                Transaction.transaction_type,
                Transaction.category_id,
                Category.name,
                Transaction.description,
                Transaction.payment_method,
            )
            .join(Category, Category.id == Transaction.category_id)
            .where(Transaction.user_id == user_id)
            .order_by(Transaction.transaction_date, Transaction.id)
        )
        if start_date is not None:
            statement = statement.where(Transaction.transaction_date >= start_date)
        if end_date is not None:
            statement = statement.where(Transaction.transaction_date <= end_date)
        return [TransactionRow(*row) for row in self.session.execute(statement).all()]
