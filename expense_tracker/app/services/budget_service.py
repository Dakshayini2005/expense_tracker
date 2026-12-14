"""Business rules and calculations for monthly budgets."""

import logging
from collections.abc import Iterable, Sequence
from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from app.core.constants import MONEY_QUANTUM
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.budget import Budget
from app.models.enums import TransactionType
from app.repositories.budget_repository import BudgetRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository, TransactionRow
from app.schemas.budget import BudgetCreate, BudgetRead, BudgetUpdate
from app.utils.date_utils import month_bounds

logger = logging.getLogger(__name__)

ZERO = Decimal("0.00")


def sum_expenses(rows: Iterable[TransactionRow], category_id: int | None = None) -> Decimal:
    """Total expenses, optionally limited to one category (None means every category)."""
    total = sum(
        (
            row.amount
            for row in rows
            if row.transaction_type == TransactionType.EXPENSE.value
            and (category_id is None or row.category_id == category_id)
        ),
        start=Decimal("0"),
    )
    return total.quantize(MONEY_QUANTUM)


def calculate_budget_status(
    budget_amount: Decimal, spent: Decimal
) -> tuple[Decimal, Decimal, bool]:
    """Return ``(remaining, utilization_percent, is_overspent)`` for a budget.

    Example: budget 20,000 and spent 12,000 -> remaining 8,000, utilization 60.00%.
    """
    remaining = (budget_amount - spent).quantize(MONEY_QUANTUM)
    if budget_amount > 0:
        utilization = (spent / budget_amount * 100).quantize(MONEY_QUANTUM)
    else:
        utilization = ZERO
    return remaining, utilization, spent > budget_amount


class BudgetService:
    """Set, track and manage monthly budgets."""

    def __init__(
        self,
        budgets: BudgetRepository,
        categories: CategoryRepository,
        transactions: TransactionRepository,
    ) -> None:
        self._budgets = budgets
        self._categories = categories
        self._transactions = transactions

    @staticmethod
    def _to_read(budget: Budget, rows: Sequence[TransactionRow]) -> BudgetRead:
        spent = sum_expenses(rows, budget.category_id)
        remaining, utilization, overspent = calculate_budget_status(budget.amount, spent)
        return BudgetRead(
            id=budget.id,
            category_id=budget.category_id,
            category_name=budget.category_name,
            amount=budget.amount,
            month=budget.month,
            year=budget.year,
            spent=spent,
            remaining=remaining,
            utilization_percent=utilization,
            is_overspent=overspent,
            created_at=budget.created_at,
            updated_at=budget.updated_at,
        )

    def _rows_for(self, user_id: int, month: int, year: int) -> list[TransactionRow]:
        start, end = month_bounds(year, month)
        return self._transactions.list_rows(user_id, start, end)

    def create(self, user_id: int, data: BudgetCreate) -> BudgetRead:
        """Set an overall (category_id null) or category budget for a month."""
        if data.category_id is not None:
            category = self._categories.get_for_user(user_id, data.category_id)
            if category is None:
                raise NotFoundError("Category not found")
            if category.type != TransactionType.EXPENSE.value:
                raise BusinessRuleError("Budgets can only be set for expense categories")

        if self._budgets.find(user_id, data.category_id, data.month, data.year):
            raise ConflictError(
                "A budget already exists for this category and month. Edit it instead."
            )

        try:
            budget = self._budgets.add(
                Budget(
                    user_id=user_id,
                    category_id=data.category_id,
                    amount=data.amount,
                    month=data.month,
                    year=data.year,
                )
            )
            self._budgets.commit()
        except IntegrityError as exc:
            self._budgets.rollback()
            raise ConflictError("A budget already exists for this category and month") from exc

        logger.info("Budget created (id=%s)", budget.id)
        return self._to_read(budget, self._rows_for(user_id, data.month, data.year))

    def list_budgets(self, user_id: int, month: int, year: int) -> list[BudgetRead]:
        """List a month's budgets with spending, remaining amount and utilization."""
        budgets = self._budgets.list_for_period(user_id, month, year)
        rows = self._rows_for(user_id, month, year)
        return [self._to_read(budget, rows) for budget in budgets]

    def _get(self, user_id: int, budget_id: int) -> Budget:
        budget = self._budgets.get_for_user(user_id, budget_id)
        if budget is None:
            raise NotFoundError("Budget not found")
        return budget

    def update(self, user_id: int, budget_id: int, data: BudgetUpdate) -> BudgetRead:
        """Change a budget's amount."""
        budget = self._get(user_id, budget_id)
        budget.amount = data.amount
        self._budgets.commit()
        self._budgets.refresh(budget)
        return self._to_read(budget, self._rows_for(user_id, budget.month, budget.year))

    def delete(self, user_id: int, budget_id: int) -> None:
        """Delete a budget."""
        budget = self._get(user_id, budget_id)
        self._budgets.delete(budget)
        self._budgets.commit()
        logger.info("Budget deleted (id=%s)", budget_id)
