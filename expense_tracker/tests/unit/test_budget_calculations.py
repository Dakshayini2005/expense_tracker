"""Budget maths (pure functions, no database)."""

from datetime import date
from decimal import Decimal

from app.repositories.transaction_repository import TransactionRow
from app.services.budget_service import calculate_budget_status, sum_expenses


def row(amount, kind="expense", category_id=1):
    return TransactionRow(
        1, date(2026, 3, 1), Decimal(amount), kind, category_id, "Cat", "d", "cash"
    )


def test_requirements_example():
    remaining, utilization, overspent = calculate_budget_status(Decimal("20000"), Decimal("12000"))
    assert remaining == Decimal("8000.00")
    assert utilization == Decimal("60.00")
    assert overspent is False


def test_exactly_on_budget_is_not_overspent():
    remaining, utilization, overspent = calculate_budget_status(Decimal("500"), Decimal("500"))
    assert (remaining, utilization, overspent) == (Decimal("0.00"), Decimal("100.00"), False)


def test_budget_exceeded():
    remaining, utilization, overspent = calculate_budget_status(Decimal("1000"), Decimal("1250.50"))
    assert remaining == Decimal("-250.50")
    assert utilization == Decimal("125.05")
    assert overspent is True


def test_nothing_spent():
    assert calculate_budget_status(Decimal("1000"), Decimal("0")) == (
        Decimal("1000.00"),
        Decimal("0.00"),
        False,
    )


def test_utilization_rounds_to_two_places():
    _, utilization, _ = calculate_budget_status(Decimal("3"), Decimal("1"))
    assert utilization == Decimal("33.33")


def test_sum_expenses_ignores_income_and_other_categories():
    rows = [row("100"), row("50.50"), row("999", kind="income"), row("70", category_id=2)]
    assert sum_expenses(rows) == Decimal("220.50")
    assert sum_expenses(rows, category_id=1) == Decimal("150.50")
    assert sum_expenses([]) == Decimal("0.00")


def test_no_floating_point_drift():
    rows = [row("0.10"), row("0.20")]
    assert sum_expenses(rows) == Decimal("0.30")
