"""Date and export helper tests."""

import csv
import io
from datetime import date

from app.utils.date_utils import month_bounds, month_label, resolve_period, year_bounds
from app.utils.export_utils import build_csv, sanitize_cell


def test_month_bounds_handles_leap_years():
    assert month_bounds(2026, 2) == (date(2026, 2, 1), date(2026, 2, 28))
    assert month_bounds(2028, 2) == (date(2028, 2, 1), date(2028, 2, 29))
    assert month_bounds(2026, 12) == (date(2026, 12, 1), date(2026, 12, 31))


def test_year_bounds_and_label():
    assert year_bounds(2026) == (date(2026, 1, 1), date(2026, 12, 31))
    assert month_label(2026, 3) == "2026-03"


def test_resolve_period_priority():
    assert resolve_period() == (None, None)
    assert resolve_period(year=2026) == (date(2026, 1, 1), date(2026, 12, 31))
    assert resolve_period(year=2026, month=2) == (date(2026, 2, 1), date(2026, 2, 28))
    assert resolve_period(month=3, today=date(2027, 6, 1)) == (date(2027, 3, 1), date(2027, 3, 31))
    explicit = resolve_period(
        year=2026, month=2, start_date=date(2026, 5, 1), end_date=date(2026, 5, 9)
    )
    assert explicit == (date(2026, 5, 1), date(2026, 5, 9))


def test_sanitize_cell():
    assert sanitize_cell("=SUM(A1)") == "'=SUM(A1)"
    assert sanitize_cell("+1") == "'+1"
    assert sanitize_cell("-1") == "'-1"
    assert sanitize_cell("@cmd") == "'@cmd"
    assert sanitize_cell("normal text") == "normal text"
    assert sanitize_cell(12) == 12


def test_build_csv_round_trip():
    data = build_csv(["a", "b"], [["x,y", "=bad"], ['"quoted"', "ok"]])
    rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"))))
    assert rows == [["a", "b"], ["x,y", "'=bad"], ['"quoted"', "ok"]]
