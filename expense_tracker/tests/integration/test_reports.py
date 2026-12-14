"""Report export tests."""

import csv
import io
from decimal import Decimal

from openpyxl import load_workbook

from tests.integration.test_transactions import make

BASE = "/api/v1/reports/export"


def test_csv_export(client, auth_headers, categories):
    make(
        client,
        auth_headers,
        categories,
        amount="123.40",
        description="Tea, with sugar",
        day="2026-01-05",
    )
    make(
        client,
        auth_headers,
        categories,
        amount="50",
        kind="income",
        category="Gifts",
        description="Birthday",
        day="2026-02-05",
    )

    response = client.get(f"{BASE}/csv", headers=auth_headers)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]

    rows = list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))
    assert rows[0] == ["Date", "Type", "Category", "Description", "Payment Method", "Amount (INR)"]
    assert len(rows) == 3
    assert rows[1] == ["2026-01-05", "expense", "Food", "Tea, with sugar", "cash", "123.40"]


def test_csv_respects_date_range(client, auth_headers, categories):
    make(client, auth_headers, categories, day="2026-01-05")
    make(client, auth_headers, categories, day="2026-03-05")
    response = client.get(
        f"{BASE}/csv",
        params={"start_date": "2026-03-01", "end_date": "2026-03-31"},
        headers=auth_headers,
    )
    assert len(response.content.decode("utf-8-sig").strip().splitlines()) == 2


def test_csv_neutralizes_formula_injection(client, auth_headers, categories):
    make(client, auth_headers, categories, description='=HYPERLINK("http://evil")')
    text = client.get(f"{BASE}/csv", headers=auth_headers).content.decode("utf-8-sig")
    assert "'=HYPERLINK" in text


def test_empty_csv_has_only_the_header(client, auth_headers):
    text = client.get(f"{BASE}/csv", headers=auth_headers).content.decode("utf-8-sig")
    assert len(text.strip().splitlines()) == 1


def test_excel_export_has_expected_sheets_and_numbers(client, auth_headers, categories):
    make(
        client,
        auth_headers,
        categories,
        amount="2000",
        kind="income",
        category="Salary",
        day="2026-01-31",
    )
    make(client, auth_headers, categories, amount="500.50", category="Food", day="2026-01-10")

    response = client.get(f"{BASE}/excel", headers=auth_headers)
    assert response.status_code == 200
    assert "spreadsheetml" in response.headers["content-type"]

    workbook = load_workbook(io.BytesIO(response.content))
    assert workbook.sheetnames == ["Summary", "Transactions", "By Category", "Monthly"]
    summary = {row[0].value: row[1].value for row in workbook["Summary"].iter_rows(min_row=2)}
    assert Decimal(str(summary["Total income"])) == Decimal("2000")
    assert Decimal(str(summary["Total expenses"])) == Decimal("500.5")
    assert summary["Highest spending category"] == "Food"
    assert workbook["Transactions"].max_row == 3
    assert workbook["By Category"]["A2"].value == "Food"


def test_export_rejects_inverted_range(client, auth_headers):
    response = client.get(
        f"{BASE}/csv",
        params={"start_date": "2026-02-01", "end_date": "2026-01-01"},
        headers=auth_headers,
    )
    assert response.status_code == 400


def test_exports_only_contain_own_data(client, auth_headers, other_headers, categories):
    make(client, auth_headers, categories, description="alice secret")
    text = client.get(f"{BASE}/csv", headers=other_headers).content.decode("utf-8-sig")
    assert "alice secret" not in text
