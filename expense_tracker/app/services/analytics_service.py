"""Financial analytics.

The calculations are pure functions over transaction rows so they are easy to
test. Amounts are converted to integer paise before aggregation, so every total
is exact (no floating-point drift) and converted back to ``Decimal`` at the end.
"""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal

import pandas as pd

from app.core.constants import MONEY_QUANTUM
from app.core.exceptions import BusinessRuleError
from app.models.enums import TransactionType
from app.repositories.transaction_repository import TransactionRepository, TransactionRow
from app.schemas.analytics import (
    CategoryTotal,
    Granularity,
    MonthlyPoint,
    PeriodPoint,
    SavingsPoint,
    SummaryResponse,
)
from app.utils.date_utils import month_label, resolve_period

INCOME = TransactionType.INCOME.value
EXPENSE = TransactionType.EXPENSE.value


def to_paise(amount: Decimal) -> int:
    """Convert rupees to integer paise (exact)."""
    return int((amount * 100).to_integral_value())


def from_paise(paise: int) -> Decimal:
    """Convert integer paise to a 2-place Decimal of rupees."""
    return (Decimal(int(paise)) / 100).quantize(MONEY_QUANTUM)


def percentage(part_paise: int, whole_paise: int) -> Decimal:
    """``part / whole`` as a percentage with 2 decimal places (0.00 if whole <= 0)."""
    if whole_paise <= 0:
        return Decimal("0.00")
    return (Decimal(int(part_paise)) / Decimal(int(whole_paise)) * 100).quantize(MONEY_QUANTUM)


def filter_rows(
    rows: Sequence[TransactionRow],
    start: date | None = None,
    end: date | None = None,
    category_id: int | None = None,
) -> list[TransactionRow]:
    """Keep rows inside an inclusive date range and (optionally) one category."""
    return [
        row
        for row in rows
        if (start is None or row.transaction_date >= start)
        and (end is None or row.transaction_date <= end)
        and (category_id is None or row.category_id == category_id)
    ]


def to_frame(rows: Sequence[TransactionRow]) -> pd.DataFrame:
    """Build a DataFrame with exact integer paise amounts."""
    if not rows:
        return pd.DataFrame(
            {
                "date": pd.Series(dtype="datetime64[ns]"),
                "paise": pd.Series(dtype="int64"),
                "type": pd.Series(dtype="object"),
                "category_id": pd.Series(dtype="int64"),
                "category_name": pd.Series(dtype="object"),
            }
        )
    return pd.DataFrame(
        {
            "date": pd.to_datetime([row.transaction_date for row in rows]),
            "paise": [to_paise(row.amount) for row in rows],
            "type": [row.transaction_type for row in rows],
            "category_id": [row.category_id for row in rows],
            "category_name": [row.category_name for row in rows],
        }
    )


def _total(frame: pd.DataFrame, transaction_type: str) -> int:
    return int(frame.loc[frame["type"] == transaction_type, "paise"].sum())


def category_totals(frame: pd.DataFrame, transaction_type: str) -> list[CategoryTotal]:
    """Totals per category for one transaction type, largest first."""
    subset = frame[frame["type"] == transaction_type]
    if subset.empty:
        return []
    grouped = (
        subset.groupby(["category_id", "category_name"], as_index=False)["paise"]
        .sum()
        .sort_values(["paise", "category_name"], ascending=[False, True])
    )
    whole = int(grouped["paise"].sum())
    return [
        CategoryTotal(
            category_id=int(item.category_id),
            category_name=str(item.category_name),
            amount=from_paise(int(item.paise)),
            percentage=percentage(int(item.paise), whole),
        )
        for item in grouped.itertuples(index=False)
    ]


def build_summary(
    all_rows: Sequence[TransactionRow], start: date | None, end: date | None
) -> SummaryResponse:
    """Headline numbers for a period, plus the all-time current balance."""
    period_rows = filter_rows(all_rows, start, end)
    period = to_frame(period_rows)
    everything = to_frame(all_rows)

    income = _total(period, INCOME)
    expenses = _total(period, EXPENSE)
    net = income - expenses
    balance = _total(everything, INCOME) - _total(everything, EXPENSE)
    top = category_totals(period, EXPENSE)

    return SummaryResponse(
        period_start=start,
        period_end=end,
        total_income=from_paise(income),
        total_expenses=from_paise(expenses),
        net_savings=from_paise(net),
        savings_rate=percentage(net, income),
        current_balance=from_paise(balance),
        transaction_count=len(period_rows),
        highest_spending_category=top[0] if top else None,
    )


def build_monthly_series(rows: Sequence[TransactionRow], year: int) -> list[MonthlyPoint]:
    """Income, expenses and net for each of the 12 months of a year (zeros included)."""
    frame = to_frame(filter_rows(rows, date(year, 1, 1), date(year, 12, 31)))
    totals = frame.groupby([frame["date"].dt.month, "type"])["paise"].sum()

    points = []
    for month in range(1, 13):
        income = int(totals.get((month, INCOME), 0))
        expenses = int(totals.get((month, EXPENSE), 0))
        points.append(
            MonthlyPoint(
                year=year,
                month=month,
                label=month_label(year, month),
                income=from_paise(income),
                expenses=from_paise(expenses),
                net=from_paise(income - expenses),
            )
        )
    return points


def build_savings_series(rows: Sequence[TransactionRow], year: int) -> list[SavingsPoint]:
    """Monthly savings (income - expenses), the running total, and the savings rate."""
    points = []
    running = 0
    for month in build_monthly_series(rows, year):
        net = to_paise(month.net)
        running += net
        points.append(
            SavingsPoint(
                year=month.year,
                month=month.month,
                label=month.label,
                net=month.net,
                cumulative=from_paise(running),
                savings_rate=percentage(net, to_paise(month.income)),
            )
        )
    return points


def build_period_series(
    rows: Sequence[TransactionRow], granularity: Granularity
) -> list[PeriodPoint]:
    """Income and expenses grouped by day, ISO week (Monday start) or month."""
    frame = to_frame(rows)
    if frame.empty:
        return []

    dates = frame["date"]
    if granularity is Granularity.DAILY:
        keys = dates.dt.strftime("%Y-%m-%d")
    elif granularity is Granularity.WEEKLY:
        keys = dates.dt.to_period("W").dt.start_time.dt.strftime("%Y-%m-%d")
    else:
        keys = dates.dt.strftime("%Y-%m")

    pivot = (
        frame.assign(period=keys)
        .pivot_table(index="period", columns="type", values="paise", aggfunc="sum", fill_value=0)
        .sort_index()
    )
    points = []
    for period, row in pivot.iterrows():
        income = int(row.get(INCOME, 0))
        expenses = int(row.get(EXPENSE, 0))
        points.append(
            PeriodPoint(
                period=str(period),
                income=from_paise(income),
                expenses=from_paise(expenses),
                net=from_paise(income - expenses),
            )
        )
    return points


def _validate_range(start: date | None, end: date | None) -> None:
    if start and end and start > end:
        raise BusinessRuleError("start_date must be on or before end_date")


class AnalyticsService:
    """Loads a user's transactions and runs the analytics calculations."""

    def __init__(self, transactions: TransactionRepository) -> None:
        self._transactions = transactions

    def summary(
        self,
        user_id: int,
        *,
        month: int | None = None,
        year: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> SummaryResponse:
        """Totals, savings and top spending category for a period (or all time)."""
        start, end = resolve_period(
            year=year, month=month, start_date=start_date, end_date=end_date
        )
        _validate_range(start, end)
        return build_summary(self._transactions.list_rows(user_id), start, end)

    def monthly(
        self, user_id: int, year: int, category_id: int | None = None
    ) -> list[MonthlyPoint]:
        """Month-by-month income and expenses for a year."""
        rows = self._transactions.list_rows(user_id, date(year, 1, 1), date(year, 12, 31))
        return build_monthly_series(filter_rows(rows, category_id=category_id), year)

    def categories(
        self,
        user_id: int,
        *,
        transaction_type: TransactionType = TransactionType.EXPENSE,
        month: int | None = None,
        year: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[CategoryTotal]:
        """Category-wise breakdown (default: expenses) for a period."""
        start, end = resolve_period(
            year=year, month=month, start_date=start_date, end_date=end_date
        )
        _validate_range(start, end)
        rows = self._transactions.list_rows(user_id, start, end)
        return category_totals(to_frame(rows), transaction_type.value)

    def savings(self, user_id: int, year: int) -> list[SavingsPoint]:
        """Monthly and cumulative savings for a year."""
        rows = self._transactions.list_rows(user_id, date(year, 1, 1), date(year, 12, 31))
        return build_savings_series(rows, year)

    def periodic(
        self,
        user_id: int,
        *,
        granularity: Granularity,
        start_date: date | None,
        end_date: date | None,
        category_id: int | None = None,
    ) -> list[PeriodPoint]:
        """Daily, weekly or monthly income/expense summaries for a date range."""
        _validate_range(start_date, end_date)
        rows = self._transactions.list_rows(user_id, start_date, end_date)
        return build_period_series(filter_rows(rows, category_id=category_id), granularity)
