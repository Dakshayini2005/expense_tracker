"""Application-wide constants."""

from decimal import Decimal

DEFAULT_EXPENSE_CATEGORIES: tuple[str, ...] = (
    "Food",
    "Transportation",
    "Shopping",
    "Education",
    "Healthcare",
    "Entertainment",
    "Bills",
    "Rent",
    "Travel",
    "Others",
)

DEFAULT_INCOME_CATEGORIES: tuple[str, ...] = (
    "Salary",
    "Freelancing",
    "Business",
    "Investments",
    "Gifts",
    "Others",
)

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

# All money is rounded to 2 decimal places (rupees and paise).
MONEY_QUANTUM = Decimal("0.01")
MAX_MONEY_DIGITS = 12
