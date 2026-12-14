"""Authentication API tests."""

from datetime import timedelta

from app.core.security import create_access_token
from tests.conftest import DEFAULT_PASSWORD

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
ME_URL = "/api/v1/auth/me"


def _payload(**overrides):
    data = {"username": "carol", "email": "carol@example.com", "password": DEFAULT_PASSWORD}
    data.update(overrides)
    return data


def test_register_creates_user_without_exposing_password(client):
    response = client.post(REGISTER_URL, json=_payload())
    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "carol"
    assert "password" not in body and "password_hash" not in body


def test_register_normalizes_case(client):
    response = client.post(REGISTER_URL, json=_payload(username="CaRoL", email="Carol@Example.COM"))
    assert response.status_code == 201
    assert response.json()["username"] == "carol"
    assert response.json()["email"] == "carol@example.com"


def test_register_seeds_default_categories(client):
    client.post(REGISTER_URL, json=_payload())
    token = client.post(LOGIN_URL, json={"username": "carol", "password": DEFAULT_PASSWORD}).json()[
        "access_token"
    ]
    response = client.get("/api/v1/categories", headers={"Authorization": f"Bearer {token}"})
    items = response.json()
    assert sum(1 for c in items if c["type"] == "expense") == 10
    assert sum(1 for c in items if c["type"] == "income") == 6
    assert {"Food", "Rent", "Salary", "Freelancing"} <= {c["name"] for c in items}


def test_duplicate_username_rejected(client):
    client.post(REGISTER_URL, json=_payload())
    response = client.post(REGISTER_URL, json=_payload(email="other@example.com"))
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "USER_ALREADY_EXISTS"


def test_duplicate_email_rejected(client):
    client.post(REGISTER_URL, json=_payload())
    response = client.post(REGISTER_URL, json=_payload(username="someone-else"))
    assert response.status_code == 409


def test_register_validation(client):
    assert client.post(REGISTER_URL, json=_payload(password="short1")).status_code == 422
    assert client.post(REGISTER_URL, json=_payload(password="onlyletters")).status_code == 422
    assert client.post(REGISTER_URL, json=_payload(password="12345678")).status_code == 422
    assert client.post(REGISTER_URL, json=_payload(email="not-an-email")).status_code == 422
    assert client.post(REGISTER_URL, json=_payload(username="a b")).status_code == 422
    assert client.post(REGISTER_URL, json={"username": "x"}).status_code == 422


def test_login_with_username_and_with_email(client):
    client.post(REGISTER_URL, json=_payload())
    by_name = client.post(LOGIN_URL, json={"username": "carol", "password": DEFAULT_PASSWORD})
    by_email = client.post(
        LOGIN_URL, json={"username": "carol@example.com", "password": DEFAULT_PASSWORD}
    )
    assert by_name.status_code == by_email.status_code == 200
    assert by_name.json()["token_type"] == "bearer"
    assert by_name.json()["expires_in"] > 0


def test_login_wrong_password_and_unknown_user_look_identical(client):
    client.post(REGISTER_URL, json=_payload())
    wrong = client.post(LOGIN_URL, json={"username": "carol", "password": "WrongPass123"})
    unknown = client.post(LOGIN_URL, json={"username": "nobody", "password": "WrongPass123"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    assert wrong.headers["www-authenticate"] == "Bearer"


def test_me_returns_current_user(client, auth_headers):
    response = client.get(ME_URL, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["username"] == "alice"


def test_protected_endpoints_require_a_token(client):
    for url in (
        "/api/v1/auth/me",
        "/api/v1/transactions",
        "/api/v1/categories",
        "/api/v1/budgets",
        "/api/v1/analytics/summary",
        "/api/v1/reports/export/csv",
    ):
        response = client.get(url)
        assert response.status_code == 401, url
        assert response.json()["error"]["code"] == "AUTHENTICATION_FAILED"


def test_invalid_and_expired_tokens_are_rejected(client, auth_headers):
    bad = client.get(ME_URL, headers={"Authorization": "Bearer not-a-real-token"})
    assert bad.status_code == 401

    expired_token = create_access_token(1, expires_delta=timedelta(seconds=-5))
    expired = client.get(ME_URL, headers={"Authorization": f"Bearer {expired_token}"})
    assert expired.status_code == 401

    ghost_token = create_access_token(99999)
    ghost = client.get(ME_URL, headers={"Authorization": f"Bearer {ghost_token}"})
    assert ghost.status_code == 401
