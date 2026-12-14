"""Analytics response schemas. All money values are exact Decimals."""

from datetime import date
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel


class Granularity(StrEnum):
    """Bucket size for period summaries."""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class CategoryTotal(BaseModel):
    """Total for one category and its share of the whole."""

    category_id: int
    category_name: str
    amount: Decimal
    percentage: Decimal


class SummaryResponse(BaseModel):
    """Headline numbers for a period (or for all time when no period is given)."""

    period_start: date | None
    period_end: date | None
    total_income: Decimal
    total_expenses: Decimal
    net_savings: Decimal
    savings_rate: Decimal
    current_balance: Decimal
    transaction_count: int
    highest_spending_category: CategoryTotal | None


class MonthlyPoint(BaseModel):
    """Income and expenses for one calendar month."""

    year: int
    month: int
    label: str
    income: Decimal
    expenses: Decimal
    net: Decimal


class SavingsPoint(BaseModel):
    """Savings for one month plus the running total for the year."""

    year: int
    month: int
    label: str
    net: Decimal
    cumulative: Decimal
    savings_rate: Decimal


class PeriodPoint(BaseModel):
    """Income and expenses for one day, week or month."""

    period: str
    income: Decimal
    expenses: Decimal
    net: Decimal
