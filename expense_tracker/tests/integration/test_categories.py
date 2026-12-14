"""Category API tests."""

URL = "/api/v1/categories"


def test_list_filters_by_type(client, auth_headers):
    expense = client.get(URL, params={"type": "expense"}, headers=auth_headers).json()
    assert len(expense) == 10
    assert all(item["type"] == "expense" for item in expense)


def test_create_custom_category(client, auth_headers):
    response = client.post(
        URL,
        json={"name": "  Pets  ", "type": "expense", "description": "Vet and food"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Pets"
    assert response.json()["description"] == "Vet and food"


def test_duplicate_category_name_is_rejected_case_insensitively(client, auth_headers):
    response = client.post(URL, json={"name": "food", "type": "expense"}, headers=auth_headers)
    assert response.status_code == 409


def test_same_name_allowed_for_different_types(client, auth_headers):
    # "Others" already exists as both income and expense by default; "Refunds" is new.
    assert (
        client.post(
            URL, json={"name": "Refunds", "type": "income"}, headers=auth_headers
        ).status_code
        == 201
    )
    assert (
        client.post(
            URL, json={"name": "Refunds", "type": "expense"}, headers=auth_headers
        ).status_code
        == 201
    )


def test_invalid_category_payloads(client, auth_headers):
    assert (
        client.post(URL, json={"name": "", "type": "expense"}, headers=auth_headers).status_code
        == 422
    )
    assert (
        client.post(URL, json={"name": "X", "type": "bogus"}, headers=auth_headers).status_code
        == 422
    )
    assert client.post(URL, json={"type": "expense"}, headers=auth_headers).status_code == 422


def test_update_category(client, auth_headers, categories):
    category_id = categories["expense:Shopping"]
    response = client.put(
        f"{URL}/{category_id}",
        json={"name": "Retail", "description": "Clothes and gadgets"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Retail"
    assert response.json()["type"] == "expense"


def test_rename_to_existing_name_conflicts(client, auth_headers, categories):
    response = client.put(
        f"{URL}/{categories['expense:Shopping']}", json={"name": "Food"}, headers=auth_headers
    )
    assert response.status_code == 409


def test_update_requires_a_field_and_type_cannot_change(client, auth_headers, categories):
    category_id = categories["expense:Shopping"]
    assert client.put(f"{URL}/{category_id}", json={}, headers=auth_headers).status_code == 422
    response = client.put(f"{URL}/{category_id}", json={"type": "income"}, headers=auth_headers)
    assert response.status_code == 422  # "type" is not editable, so nothing is left to update


def test_delete_unused_category(client, auth_headers, categories):
    category_id = categories["expense:Travel"]
    assert client.delete(f"{URL}/{category_id}", headers=auth_headers).status_code == 204
    assert (
        client.put(f"{URL}/{category_id}", json={"name": "x"}, headers=auth_headers).status_code
        == 404
    )


def test_delete_category_in_use_is_blocked(client, auth_headers, categories):
    category_id = categories["expense:Food"]
    client.post(
        "/api/v1/transactions",
        json={
            "amount": "250.00",
            "category_id": category_id,
            "transaction_type": "expense",
            "description": "Lunch",
            "transaction_date": "2026-01-10",
        },
        headers=auth_headers,
    )
    response = client.delete(f"{URL}/{category_id}", headers=auth_headers)
    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "CATEGORY_IN_USE"
    assert error["details"] == {"transaction_count": 1}
    # still there
    assert any(item["id"] == category_id for item in client.get(URL, headers=auth_headers).json())


def test_categories_are_isolated_between_users(client, auth_headers, other_headers, categories):
    category_id = categories["expense:Food"]
    assert (
        client.put(
            f"{URL}/{category_id}", json={"name": "Hacked"}, headers=other_headers
        ).status_code
        == 404
    )
    assert client.delete(f"{URL}/{category_id}", headers=other_headers).status_code == 404
    bob_ids = {item["id"] for item in client.get(URL, headers=other_headers).json()}
    assert category_id not in bob_ids
