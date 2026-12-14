"""Budget API tests."""

from decimal import Decimal

from tests.integration.test_transactions import make

URL = "/api/v1/budgets"


def create_budget(client, headers, amount="20000", month=3, year=2026, category_id=None):
    payload = {"amount": amount, "month": month, "year": year}
    if category_id is not None:
        payload["category_id"] = category_id
    return client.post(URL, json=payload, headers=headers)


def test_overall_budget_tracks_spending(client, auth_headers, categories):
    """The example from the requirements: 20,000 budget, 12,000 spent."""
    make(client, auth_headers, categories, amount="7000", category="Rent", day="2026-03-01")
    make(client, auth_headers, categories, amount="5000", category="Food", day="2026-03-12")
    # income and other months must not count
    make(
        client,
        auth_headers,
        categories,
        amount="90000",
        kind="income",
        category="Salary",
        day="2026-03-01",
    )
    make(client, auth_headers, categories, amount="999", category="Food", day="2026-02-28")

    created = create_budget(client, auth_headers)
    assert created.status_code == 201
    body = created.json()
    assert Decimal(body["spent"]) == Decimal("12000.00")
    assert Decimal(body["remaining"]) == Decimal("8000.00")
    assert Decimal(body["utilization_percent"]) == Decimal("60.00")
    assert body["is_overspent"] is False
    assert body["category_id"] is None and body["category_name"] is None


def test_category_budget_only_counts_that_category(client, auth_headers, categories):
    make(client, auth_headers, categories, amount="1500", category="Food", day="2026-03-05")
    make(client, auth_headers, categories, amount="9000", category="Rent", day="2026-03-01")
    body = create_budget(
        client, auth_headers, "3000", category_id=categories["expense:Food"]
    ).json()
    assert Decimal(body["spent"]) == Decimal("1500.00")
    assert Decimal(body["utilization_percent"]) == Decimal("50.00")
    assert body["category_name"] == "Food"


def test_overspending_is_flagged(client, auth_headers, categories):
    make(client, auth_headers, categories, amount="1200", category="Food", day="2026-03-05")
    body = create_budget(
        client, auth_headers, "1000", category_id=categories["expense:Food"]
    ).json()
    assert body["is_overspent"] is True
    assert Decimal(body["remaining"]) == Decimal("-200.00")
    assert Decimal(body["utilization_percent"]) == Decimal("120.00")


def test_month_without_expenses(client, auth_headers):
    body = create_budget(client, auth_headers, "5000", month=7).json()
    assert Decimal(body["spent"]) == Decimal("0.00")
    assert Decimal(body["utilization_percent"]) == Decimal("0.00")
    assert body["is_overspent"] is False


def test_list_budgets_for_a_month(client, auth_headers, categories):
    create_budget(client, auth_headers, "20000")
    create_budget(client, auth_headers, "3000", category_id=categories["expense:Food"])
    create_budget(client, auth_headers, "1000", month=4)
    items = client.get(URL, params={"month": 3, "year": 2026}, headers=auth_headers).json()
    assert len(items) == 2
    assert items[0]["category_id"] is None  # overall budget first
    assert client.get(URL, params={"month": 5, "year": 2026}, headers=auth_headers).json() == []


def test_duplicate_budget_conflicts(client, auth_headers, categories):
    assert create_budget(client, auth_headers).status_code == 201
    assert create_budget(client, auth_headers, "999").status_code == 409
    food = categories["expense:Food"]
    assert create_budget(client, auth_headers, "100", category_id=food).status_code == 201
    assert create_budget(client, auth_headers, "200", category_id=food).status_code == 409
    # a different month is fine
    assert create_budget(client, auth_headers, "200", month=4, category_id=food).status_code == 201


def test_budget_validation(client, auth_headers, categories):
    assert create_budget(client, auth_headers, "0").status_code == 422
    assert create_budget(client, auth_headers, "-5").status_code == 422
    assert create_budget(client, auth_headers, "100", month=13).status_code == 422
    assert create_budget(client, auth_headers, "100", year=1900).status_code == 422
    assert create_budget(client, auth_headers, "100", category_id=99999).status_code == 404
    income_budget = create_budget(
        client, auth_headers, "100", category_id=categories["income:Salary"]
    )
    assert income_budget.status_code == 400


def test_update_and_delete_budget(client, auth_headers, categories):
    make(client, auth_headers, categories, amount="500", day="2026-03-05")
    budget = create_budget(client, auth_headers, "1000").json()
    updated = client.put(f"{URL}/{budget['id']}", json={"amount": "2000"}, headers=auth_headers)
    assert updated.status_code == 200
    assert Decimal(updated.json()["utilization_percent"]) == Decimal("25.00")
    assert (
        client.put(f"{URL}/{budget['id']}", json={"amount": "0"}, headers=auth_headers).status_code
        == 422
    )

    assert client.delete(f"{URL}/{budget['id']}", headers=auth_headers).status_code == 204
    assert client.delete(f"{URL}/{budget['id']}", headers=auth_headers).status_code == 404


def test_budgets_are_isolated_between_users(client, auth_headers, other_headers):
    budget = create_budget(client, auth_headers).json()
    assert (
        client.put(f"{URL}/{budget['id']}", json={"amount": "1"}, headers=other_headers).status_code
        == 404
    )
    assert client.delete(f"{URL}/{budget['id']}", headers=other_headers).status_code == 404
    assert client.get(URL, params={"month": 3, "year": 2026}, headers=other_headers).json() == []
    # the other user can set their own budget for the same month
    assert create_budget(client, other_headers).status_code == 201


def test_deleting_a_budgeted_category_removes_its_budget(client, auth_headers, categories):
    category_id = categories["expense:Travel"]
    create_budget(client, auth_headers, "5000", category_id=category_id)
    assert (
        client.delete(f"/api/v1/categories/{category_id}", headers=auth_headers).status_code == 204
    )
    assert client.get(URL, params={"month": 3, "year": 2026}, headers=auth_headers).json() == []
