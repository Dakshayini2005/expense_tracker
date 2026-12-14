"""Health-check and error-format tests."""


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "environment": "testing", "database": "connected"}


def test_unknown_route_uses_standard_error_format(client):
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    body = response.json()["error"]
    assert body["code"] == "HTTP_ERROR"
    assert "message" in body


def test_validation_error_format(client, auth_headers):
    response = client.post("/api/v1/transactions", json={}, headers=auth_headers)
    assert response.status_code == 422
    body = response.json()["error"]
    assert body["code"] == "VALIDATION_ERROR"
    fields = {item["field"] for item in body["details"]}
    assert {"amount", "category_id", "transaction_type", "description"} <= fields
