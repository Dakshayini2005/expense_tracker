"""Analytics maths on plain rows (no database)."""

from datetime import date
from decimal import Decimal

from app.repositories.transaction_repository import TransactionRow
from app.schemas.analytics import Granularity
from app.services.analytics_service import (
    build_monthly_series,
    build_period_series,
    build_savings_series,
    build_summary,
    category_totals,
    filter_rows,
    from_paise,
    percentage,
    to_frame,
    to_paise,
)

_next_id = iter(range(1, 1000))


def row(day, amount, kind="expense", category=("Food", 1)):
    name, category_id = category
    return TransactionRow(
        next(_next_id), day, Decimal(amount), kind, category_id, name, "d", "cash"
    )


ROWS = [
    row(date(2026, 1, 2), "50000", "income", ("Salary", 10)),
    row(date(2026, 1, 5), "8000", category=("Rent", 2)),
    row(date(2026, 1, 20), "2000", category=("Food", 1)),
    row(date(2026, 2, 3), "3000", category=("Food", 1)),
    row(date(2026, 2, 28), "40000", "income", ("Salary", 10)),
]


def test_paise_conversion_is_exact():
    assert to_paise(Decimal("1234.56")) == 123456
    assert from_paise(123456) == Decimal("1234.56")
    assert from_paise(to_paise(Decimal("0.10")) + to_paise(Decimal("0.20"))) == Decimal("0.30")


def test_percentage():
    assert percentage(1, 3) == Decimal("33.33")
    assert percentage(5, 0) == Decimal("0.00")
    assert percentage(-50, 100) == Decimal("-50.00")


def test_summary_for_a_period_and_all_time():
    january = build_summary(ROWS, date(2026, 1, 1), date(2026, 1, 31))
    assert january.total_income == Decimal("50000.00")
    assert january.total_expenses == Decimal("10000.00")
    assert january.net_savings == Decimal("40000.00")
    assert january.savings_rate == Decimal("80.00")
    assert january.transaction_count == 3
    assert january.highest_spending_category.category_name == "Rent"
    assert january.current_balance == Decimal("77000.00")  # all-time, not just January

    everything = build_summary(ROWS, None, None)
    assert everything.total_income == Decimal("90000.00")
    assert everything.net_savings == Decimal("77000.00")


def test_summary_with_no_data():
    summary = build_summary([], None, None)
    assert summary.total_income == summary.total_expenses == Decimal("0.00")
    assert summary.savings_rate == Decimal("0.00")
    assert summary.highest_spending_category is None
    assert summary.transaction_count == 0


def test_summary_for_a_month_with_no_expenses():
    summary = build_summary(
        [row(date(2026, 4, 1), "100", "income", ("Gifts", 11))], date(2026, 4, 1), date(2026, 4, 30)
    )
    assert summary.total_expenses == Decimal("0.00")
    assert summary.highest_spending_category is None
    assert summary.savings_rate == Decimal("100.00")


def test_negative_savings_when_spending_exceeds_income():
    rows = [row(date(2026, 1, 1), "100", "income", ("Gifts", 11)), row(date(2026, 1, 2), "150")]
    summary = build_summary(rows, None, None)
    assert summary.net_savings == Decimal("-50.00")
    assert summary.savings_rate == Decimal("-50.00")


def test_category_totals_sorted_with_percentages():
    totals = category_totals(to_frame(ROWS), "expense")
    assert [item.category_name for item in totals] == ["Rent", "Food"]
    assert totals[0].amount == Decimal("8000.00") and totals[0].percentage == Decimal("61.54")
    assert totals[1].amount == Decimal("5000.00") and totals[1].percentage == Decimal("38.46")
    assert category_totals(to_frame([]), "expense") == []


def test_monthly_series_always_has_twelve_months():
    points = build_monthly_series(ROWS, 2026)
    assert [point.month for point in points] == list(range(1, 13))
    assert points[0].income == Decimal("50000.00") and points[0].expenses == Decimal("10000.00")
    assert points[1].net == Decimal("37000.00")
    assert points[2].income == points[2].expenses == Decimal("0.00")
    assert all(point.income == 0 for point in build_monthly_series(ROWS, 2025))


def test_savings_series_is_cumulative():
    points = build_savings_series(ROWS, 2026)
    assert points[0].net == Decimal("40000.00") and points[0].cumulative == Decimal("40000.00")
    assert points[1].cumulative == Decimal("77000.00")
    assert points[11].cumulative == Decimal("77000.00")


def test_period_series_granularities():
    assert [p.period for p in build_period_series(ROWS, Granularity.MONTHLY)] == [
        "2026-01",
        "2026-02",
    ]
    assert len(build_period_series(ROWS, Granularity.DAILY)) == 5
    weekly = build_period_series(ROWS, Granularity.WEEKLY)
    assert weekly[0].period == "2025-12-29"
    assert build_period_series([], Granularity.DAILY) == []


def test_filter_rows():
    assert len(filter_rows(ROWS, date(2026, 2, 1), None)) == 2
    assert len(filter_rows(ROWS, None, date(2026, 1, 5))) == 2
    assert len(filter_rows(ROWS, category_id=1)) == 2
    assert filter_rows([], date(2026, 1, 1), date(2026, 1, 2)) == []
