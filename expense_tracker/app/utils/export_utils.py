"""Helpers that turn tabular data into CSV and Excel files."""

import csv
import io
from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

# Excel number format with Indian digit grouping (12,34,567.89).
INDIAN_NUMBER_FORMAT = "[>=10000000]##\\,##\\,##\\,##0.00;[>=100000]##\\,##\\,##0.00;##,##0.00"

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_cell(value: Any) -> Any:
    """Neutralise spreadsheet formula injection in user-supplied text.

    A description such as ``=HYPERLINK(...)`` would run as a formula when the
    file is opened in Excel. Prefixing an apostrophe turns it into plain text.
    """
    if isinstance(value, str) and value.startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value


def build_csv(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> bytes:
    """Return a UTF-8 CSV (with BOM so Excel detects the encoding)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([sanitize_cell(cell) for cell in row])
    return buffer.getvalue().encode("utf-8-sig")


@dataclass
class Sheet:
    """One worksheet: a title, a header row, data rows and which columns are money."""

    title: str
    headers: Sequence[str]
    rows: Sequence[Sequence[Any]]
    money_columns: Sequence[int] = field(default_factory=tuple)


def build_excel(sheets: Sequence[Sheet]) -> bytes:
    """Build an .xlsx workbook with one formatted worksheet per ``Sheet``."""
    workbook = Workbook()
    workbook.remove(workbook.active)  # type: ignore[arg-type]

    header_fill = PatternFill("solid", fgColor="1F3A5F")
    header_font = Font(bold=True, color="FFFFFF")

    for sheet in sheets:
        worksheet = workbook.create_sheet(title=sheet.title[:31])
        worksheet.append(list(sheet.headers))
        for cell in worksheet[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")

        for row in sheet.rows:
            worksheet.append([_excel_value(sanitize_cell(cell)) for cell in row])

        for column_index in sheet.money_columns:
            for cell in worksheet.iter_cols(
                min_col=column_index + 1,
                max_col=column_index + 1,
                min_row=2,
            ):
                for item in cell:
                    item.number_format = INDIAN_NUMBER_FORMAT

        for index, header in enumerate(sheet.headers, start=1):
            longest = max(
                [len(str(header))] + [len(str(row[index - 1])) for row in sheet.rows if row]
            )
            worksheet.column_dimensions[get_column_letter(index)].width = min(longest + 3, 60)
        worksheet.freeze_panes = "A2"

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _excel_value(value: Any) -> Any:
    """Excel has no Decimal type; store money as a number rounded to 2 places."""
    if isinstance(value, Decimal):
        return float(value)
    return value
