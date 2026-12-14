"""Database access for budgets."""

from collections.abc import Sequence

from sqlalchemy import select

from app.models.budget import Budget
from app.repositories.base import BaseRepository


class BudgetRepository(BaseRepository):
    """Queries and writes for the ``budgets`` table."""

    def add(self, budget: Budget) -> Budget:
        """Stage a new budget and assign its id."""
        self.session.add(budget)
        self.session.flush()
        return budget

    def get_for_user(self, user_id: int, budget_id: int) -> Budget | None:
        """Find a budget only if it belongs to the user."""
        return self.session.scalar(
            select(Budget).where(Budget.id == budget_id, Budget.user_id == user_id)
        )

    def list_for_period(self, user_id: int, month: int, year: int) -> Sequence[Budget]:
        """List a user's budgets for one month (overall budget first)."""
        statement = (
            select(Budget)
            .where(Budget.user_id == user_id, Budget.month == month, Budget.year == year)
            .order_by(Budget.category_id.is_not(None), Budget.id)
        )
        return self.session.scalars(statement).unique().all()

    def find(self, user_id: int, category_id: int | None, month: int, year: int) -> Budget | None:
        """Find the budget for a category (or the overall budget) in a month."""
        statement = select(Budget).where(
            Budget.user_id == user_id, Budget.month == month, Budget.year == year
        )
        if category_id is None:
            statement = statement.where(Budget.category_id.is_(None))
        else:
            statement = statement.where(Budget.category_id == category_id)
        return self.session.scalar(statement)

    def delete(self, budget: Budget) -> None:
        """Stage the deletion of a budget."""
        self.session.delete(budget)
        self.session.flush()
