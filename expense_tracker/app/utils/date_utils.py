"""Pure helper functions for working with dates and periods."""

import calendar
from datetime import date


def month_bounds(year: int, month: int) -> tuple[date, date]:
    """Return the first and last day of a month."""
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def year_bounds(year: int) -> tuple[date, date]:
    """Return the first and last day of a year."""
    return date(year, 1, 1), date(year, 12, 31)


def resolve_period(
    *,
    year: int | None = None,
    month: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    today: date | None = None,
) -> tuple[date | None, date | None]:
    """Turn the different ways of asking for a period into (start, end).

    Priority: an explicit date range, then a month, then a whole year. With no
    arguments the period is unbounded (``(None, None)``). A month without a year
    uses the current year.
    """
    if start_date is not None or end_date is not None:
        return start_date, end_date
    if month is not None:
        resolved_year = year if year is not None else (today or date.today()).year
        return month_bounds(resolved_year, month)
    if year is not None:
        return year_bounds(year)
    return None, None


def month_label(year: int, month: int) -> str:
    """Format a month as ``YYYY-MM``."""
    return f"{year:04d}-{month:02d}"
