"""Analytics API tests."""

from decimal import Decimal

from tests.integration.test_transactions import make

BASE = "/api/v1/analytics"


def seed(client, headers, categories):
    make(
        client,
        headers,
        categories,
        amount="50000",
        kind="income",
        category="Salary",
        day="2026-01-31",
    )
    make(client, headers, categories, amount="8000", category="Rent", day="2026-01-02")
    make(client, headers, categories, amount="2000", category="Food", day="2026-01-15")
    make(
        client,
        headers,
        categories,
        amount="50000",
        kind="income",
        category="Salary",
        day="2026-02-28",
    )
    make(client, headers, categories, amount="3000", category="Food", day="2026-02-10")
    make(client, headers, categories, amount="1000", category="Travel", day="2026-02-11")


def test_empty_history_returns_zeros(client, auth_headers):
    summary = client.get(f"{BASE}/summary", headers=auth_headers).json()
    assert Decimal(summary["total_income"]) == 0
    assert Decimal(summary["total_expenses"]) == 0
    assert Decimal(summary["savings_rate"]) == 0
    assert summary["highest_spending_category"] is None
    assert summary["transaction_count"] == 0

    monthly = client.get(f"{BASE}/monthly", params={"year": 2026}, headers=auth_headers).json()
    assert len(monthly) == 12 and all(Decimal(point["income"]) == 0 for point in monthly)
    assert client.get(f"{BASE}/categories", headers=auth_headers).json() == []
    assert client.get(f"{BASE}/periodic", headers=auth_headers).json() == []
    assert (
        len(client.get(f"{BASE}/savings", params={"year": 2026}, headers=auth_headers).json()) == 12
    )


def test_summary_for_all_time_and_for_a_month(client, auth_headers, categories):
    seed(client, auth_headers, categories)

    everything = client.get(f"{BASE}/summary", headers=auth_headers).json()
    assert Decimal(everything["total_income"]) == Decimal("100000.00")
    assert Decimal(everything["total_expenses"]) == Decimal("14000.00")
    assert Decimal(everything["net_savings"]) == Decimal("86000.00")
    assert Decimal(everything["savings_rate"]) == Decimal("86.00")
    assert everything["highest_spending_category"]["category_name"] == "Rent"

    feb = client.get(
        f"{BASE}/summary", params={"month": 2, "year": 2026}, headers=auth_headers
    ).json()
    assert Decimal(feb["total_expenses"]) == Decimal("4000.00")
    assert Decimal(feb["net_savings"]) == Decimal("46000.00")
    assert feb["highest_spending_category"]["category_name"] == "Food"
    # the balance is always the all-time balance
    assert Decimal(feb["current_balance"]) == Decimal("86000.00")

    ranged = client.get(
        f"{BASE}/summary",
        params={"start_date": "2026-01-01", "end_date": "2026-01-31"},
        headers=auth_headers,
    ).json()
    assert Decimal(ranged["total_expenses"]) == Decimal("10000.00")


def test_summary_rejects_inverted_range(client, auth_headers):
    response = client.get(
        f"{BASE}/summary",
        params={"start_date": "2026-02-01", "end_date": "2026-01-01"},
        headers=auth_headers,
    )
    assert response.status_code == 400


def test_monthly_series_includes_empty_months(client, auth_headers, categories):
    seed(client, auth_headers, categories)
    points = client.get(f"{BASE}/monthly", params={"year": 2026}, headers=auth_headers).json()
    assert len(points) == 12
    assert Decimal(points[0]["expenses"]) == Decimal("10000.00")
    assert Decimal(points[1]["income"]) == Decimal("50000.00")
    assert Decimal(points[5]["income"]) == 0 and Decimal(points[5]["expenses"]) == 0
    assert points[0]["label"] == "2026-01"


def test_monthly_series_can_be_filtered_by_category(client, auth_headers, categories):
    seed(client, auth_headers, categories)
    points = client.get(
        f"{BASE}/monthly",
        params={"year": 2026, "category_id": categories["expense:Food"]},
        headers=auth_headers,
    ).json()
    assert Decimal(points[0]["expenses"]) == Decimal("2000.00")
    assert Decimal(points[1]["expenses"]) == Decimal("3000.00")
    assert Decimal(points[0]["income"]) == 0


def test_category_breakdown(client, auth_headers, categories):
    seed(client, auth_headers, categories)
    items = client.get(f"{BASE}/categories", headers=auth_headers).json()
    assert [item["category_name"] for item in items] == ["Rent", "Food", "Travel"]
    assert Decimal(items[0]["amount"]) == Decimal("8000.00")
    assert Decimal(items[0]["percentage"]) == Decimal("57.14")
    assert Decimal(items[2]["percentage"]) == Decimal("7.14")

    income = client.get(
        f"{BASE}/categories", params={"transaction_type": "income"}, headers=auth_headers
    ).json()
    assert income[0]["category_name"] == "Salary"


def test_savings_trend(client, auth_headers, categories):
    seed(client, auth_headers, categories)
    points = client.get(f"{BASE}/savings", params={"year": 2026}, headers=auth_headers).json()
    assert Decimal(points[0]["net"]) == Decimal("40000.00")
    assert Decimal(points[1]["net"]) == Decimal("46000.00")
    assert Decimal(points[1]["cumulative"]) == Decimal("86000.00")
    assert Decimal(points[11]["cumulative"]) == Decimal("86000.00")
    assert Decimal(points[0]["savings_rate"]) == Decimal("80.00")


def test_periodic_summaries(client, auth_headers, categories):
    seed(client, auth_headers, categories)
    monthly = client.get(
        f"{BASE}/periodic", params={"granularity": "monthly"}, headers=auth_headers
    ).json()
    assert [point["period"] for point in monthly] == ["2026-01", "2026-02"]

    daily = client.get(
        f"{BASE}/periodic", params={"granularity": "daily"}, headers=auth_headers
    ).json()
    assert len(daily) == 6

    weekly = client.get(
        f"{BASE}/periodic", params={"granularity": "weekly"}, headers=auth_headers
    ).json()
    assert weekly[0]["period"] == "2025-12-29"  # Monday of the week containing 2026-01-02
    assert sum(Decimal(point["expenses"]) for point in weekly) == Decimal("14000.00")


def test_analytics_are_isolated_between_users(client, auth_headers, other_headers, categories):
    seed(client, auth_headers, categories)
    summary = client.get(f"{BASE}/summary", headers=other_headers).json()
    assert Decimal(summary["total_income"]) == 0
    assert client.get(f"{BASE}/categories", headers=other_headers).json() == []
