"""Transaction API tests."""

from datetime import date, timedelta
from decimal import Decimal

URL = "/api/v1/transactions"


def make(
    client,
    headers,
    categories,
    *,
    amount="100.00",
    kind="expense",
    category="Food",
    description="Test",
    day="2026-03-15",
    method="cash",
):
    """Create a transaction through the API and return the response."""
    return client.post(
        URL,
        json={
            "amount": amount,
            "category_id": categories[f"{kind}:{category}"],
            "transaction_type": kind,
            "description": description,
            "transaction_date": day,
            "payment_method": method,
        },
        headers=headers,
    )


def test_create_and_get_transaction(client, auth_headers, categories):
    response = make(client, auth_headers, categories, amount="1234.50", description="Groceries")
    assert response.status_code == 201
    body = response.json()
    assert Decimal(body["amount"]) == Decimal("1234.50")
    assert body["category_name"] == "Food"
    assert body["payment_method"] == "cash"

    fetched = client.get(f"{URL}/{body['id']}", headers=auth_headers)
    assert fetched.status_code == 200
    assert fetched.json()["description"] == "Groceries"


def test_amount_keeps_exact_decimal_value(client, auth_headers, categories):
    body = make(client, auth_headers, categories, amount="0.10").json()
    other = make(client, auth_headers, categories, amount="0.20").json()
    assert Decimal(body["amount"]) + Decimal(other["amount"]) == Decimal("0.30")


def test_invalid_amounts_rejected(client, auth_headers, categories):
    for bad in ("0", "0.00", "-50", "12.345", "abc", "1000000000000"):
        response = make(client, auth_headers, categories, amount=bad)
        assert response.status_code == 422, bad


def test_missing_fields_rejected(client, auth_headers, categories):
    response = client.post(URL, json={"amount": "10"}, headers=auth_headers)
    assert response.status_code == 422


def test_invalid_and_future_dates_rejected(client, auth_headers, categories):
    assert make(client, auth_headers, categories, day="2026-13-45").status_code == 422
    assert make(client, auth_headers, categories, day="not-a-date").status_code == 422
    assert make(client, auth_headers, categories, day="1999-12-31").status_code == 422
    future = (date.today() + timedelta(days=30)).isoformat()
    assert make(client, auth_headers, categories, day=future).status_code == 422


def test_invalid_category_rejected(client, auth_headers, categories):
    response = client.post(
        URL,
        json={
            "amount": "10",
            "category_id": 99999,
            "transaction_type": "expense",
            "description": "x",
            "transaction_date": "2026-01-01",
        },
        headers=auth_headers,
    )
    assert response.status_code == 404


def test_category_type_must_match_transaction_type(client, auth_headers, categories):
    response = client.post(
        URL,
        json={
            "amount": "10",
            "category_id": categories["income:Salary"],
            "transaction_type": "expense",
            "description": "x",
            "transaction_date": "2026-01-01",
        },
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BUSINESS_RULE_VIOLATION"


def test_update_transaction(client, auth_headers, categories):
    created = make(client, auth_headers, categories).json()
    response = client.put(
        f"{URL}/{created['id']}",
        json={
            "amount": "999.99",
            "description": "Updated",
            "category_id": categories["expense:Travel"],
        },
        headers=auth_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert Decimal(body["amount"]) == Decimal("999.99")
    assert body["description"] == "Updated"
    assert body["category_name"] == "Travel"
    assert body["transaction_date"] == "2026-03-15"  # untouched


def test_update_validation(client, auth_headers, categories):
    created = make(client, auth_headers, categories).json()
    url = f"{URL}/{created['id']}"
    assert client.put(url, json={}, headers=auth_headers).status_code == 422
    assert client.put(url, json={"amount": "-1"}, headers=auth_headers).status_code == 422
    assert client.put(url, json={"amount": None}, headers=auth_headers).status_code == 422
    # switching to an income type while keeping an expense category is a rule violation
    assert (
        client.put(url, json={"transaction_type": "income"}, headers=auth_headers).status_code
        == 400
    )


def test_delete_transaction(client, auth_headers, categories):
    created = make(client, auth_headers, categories).json()
    assert client.delete(f"{URL}/{created['id']}", headers=auth_headers).status_code == 204
    assert client.get(f"{URL}/{created['id']}", headers=auth_headers).status_code == 404
    assert client.delete(f"{URL}/{created['id']}", headers=auth_headers).status_code == 404


def test_empty_history(client, auth_headers):
    response = client.get(URL, headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "page": 1, "page_size": 20}


def _seed(client, headers, categories):
    make(
        client,
        headers,
        categories,
        amount="100",
        category="Food",
        description="Pizza night",
        day="2026-01-05",
        method="upi",
    )
    make(
        client,
        headers,
        categories,
        amount="2500",
        category="Rent",
        description="January rent",
        day="2026-01-01",
        method="net_banking",
    )
    make(
        client,
        headers,
        categories,
        amount="50000",
        kind="income",
        category="Salary",
        description="Salary Jan",
        day="2026-01-31",
        method="net_banking",
    )
    make(
        client,
        headers,
        categories,
        amount="300",
        category="Food",
        description="100% organic_veg",
        day="2026-02-10",
        method="card",
    )


def test_filters(client, auth_headers, categories):
    _seed(client, auth_headers, categories)

    def total(**params):
        return client.get(URL, params=params, headers=auth_headers).json()["total"]

    assert total() == 4
    assert total(transaction_type="income") == 1
    assert total(transaction_type="expense") == 3
    assert total(category_id=categories["expense:Food"]) == 2
    assert total(payment_method="upi") == 1
    assert total(start_date="2026-01-01", end_date="2026-01-31") == 3
    assert total(start_date="2026-02-01") == 1
    assert total(end_date="2025-12-31") == 0
    assert total(transaction_type="expense", start_date="2026-01-01", end_date="2026-01-31") == 2


def test_search_is_case_insensitive_and_literal(client, auth_headers, categories):
    _seed(client, auth_headers, categories)

    def found(term):
        return client.get(URL, params={"search": term}, headers=auth_headers).json()["total"]

    assert found("PIZZA") == 1
    assert found("rent") == 1
    assert found("100%") == 1  # % is matched literally, not as a wildcard
    assert found("organic_veg") == 1
    assert found("%") == 1
    assert found("zzz") == 0


def test_sorting_and_pagination(client, auth_headers, categories):
    _seed(client, auth_headers, categories)
    by_amount = client.get(
        URL, params={"sort_by": "amount", "order": "desc"}, headers=auth_headers
    ).json()
    amounts = [Decimal(item["amount"]) for item in by_amount["items"]]
    assert amounts == sorted(amounts, reverse=True)

    oldest = client.get(
        URL, params={"sort_by": "transaction_date", "order": "asc"}, headers=auth_headers
    ).json()
    assert oldest["items"][0]["description"] == "January rent"

    page = client.get(URL, params={"page": 2, "page_size": 3}, headers=auth_headers).json()
    assert page["total"] == 4 and len(page["items"]) == 1 and page["page"] == 2


def test_bad_query_parameters(client, auth_headers):
    assert client.get(URL, params={"page": 0}, headers=auth_headers).status_code == 422
    assert client.get(URL, params={"page_size": 1000}, headers=auth_headers).status_code == 422
    assert client.get(URL, params={"sort_by": "bogus"}, headers=auth_headers).status_code == 422
    response = client.get(
        URL, params={"start_date": "2026-02-01", "end_date": "2026-01-01"}, headers=auth_headers
    )
    assert response.status_code == 422


def test_transactions_are_isolated_between_users(client, auth_headers, other_headers, categories):
    created = make(client, auth_headers, categories).json()
    assert client.get(f"{URL}/{created['id']}", headers=other_headers).status_code == 404
    assert (
        client.put(
            f"{URL}/{created['id']}", json={"description": "x"}, headers=other_headers
        ).status_code
        == 404
    )
    assert client.delete(f"{URL}/{created['id']}", headers=other_headers).status_code == 404
    assert client.get(URL, headers=other_headers).json()["total"] == 0


def test_cannot_use_another_users_category(client, auth_headers, other_headers, categories):
    response = client.post(
        URL,
        json={
            "amount": "10",
            "category_id": categories["expense:Food"],
            "transaction_type": "expense",
            "description": "sneaky",
            "transaction_date": "2026-01-01",
        },
        headers=other_headers,
    )
    assert response.status_code == 404
