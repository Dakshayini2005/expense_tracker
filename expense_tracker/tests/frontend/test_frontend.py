"""Frontend tests.

The Streamlit pages are executed headlessly with ``streamlit.testing`` while the
frontend's HTTP calls are routed straight into the real FastAPI app (in-memory
database). So these are true end-to-end smoke tests: UI -> HTTP client -> API -> DB.
"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from tests.conftest import DEFAULT_PASSWORD
from tests.integration.test_budgets import create_budget
from tests.integration.test_transactions import make

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
API_PREFIX = "/api/v1"


@pytest.fixture
def frontend(client, monkeypatch):
    """Route the frontend's ``requests`` calls into the in-process API."""
    monkeypatch.syspath_prepend(str(FRONTEND_DIR))

    def fake_request(method, url, params=None, json=None, headers=None, timeout=None):
        path = url.split(API_PREFIX, 1)[1]
        return client.request(
            method, f"{API_PREFIX}{path}", params=params, json=json, headers=headers
        )

    import api_client

    monkeypatch.setattr(api_client.requests, "request", fake_request)
    return client


@pytest.fixture
def seeded(frontend, auth_headers, categories):
    """Alice with a few transactions and budgets, plus a logged-in session state."""
    make(frontend, auth_headers, categories, amount="1500", category="Food", day="2026-03-02")
    make(frontend, auth_headers, categories, amount="9000", category="Rent", day="2026-03-01")
    make(
        frontend,
        auth_headers,
        categories,
        amount="60000",
        kind="income",
        category="Salary",
        day="2026-03-01",
    )
    create_budget(frontend, auth_headers, "20000", month=3, year=2026)
    create_budget(
        frontend, auth_headers, "1000", month=3, year=2026, category_id=categories["expense:Food"]
    )
    token = auth_headers["Authorization"].split()[1]
    user = frontend.get(f"{API_PREFIX}/auth/me", headers=auth_headers).json()
    return {"token": token, "user": user}


def run_page(module_name: str, session: dict) -> AppTest:
    script = (
        "import importlib\n"
        "import streamlit as st\n"
        "from session import init_session\n"
        "init_session()\n"
        f"importlib.import_module('pages.{module_name}').render()\n"
    )
    app = AppTest.from_string(script, default_timeout=30)
    app.session_state["token"] = session["token"]
    app.session_state["user"] = session["user"]
    return app.run()


@pytest.mark.parametrize(
    "module_name",
    ["dashboard", "transactions", "add_transaction", "budgets", "analytics", "reports", "settings"],
)
def test_every_page_renders_without_errors(seeded, module_name):
    app = run_page(module_name, seeded)
    assert not app.exception, [e.value for e in app.exception]
    assert not app.error, [e.value for e in app.error]


def test_dashboard_shows_summary_cards(seeded):
    app = run_page("dashboard", seeded)
    labels = {metric.label for metric in app.metric}
    assert {"Income", "Expenses", "Current balance", "Savings"} <= labels


def test_pages_render_for_a_brand_new_user_with_no_data(frontend, auth_headers):
    token = auth_headers["Authorization"].split()[1]
    user = frontend.get(f"{API_PREFIX}/auth/me", headers=auth_headers).json()
    session = {"token": token, "user": user}
    for module_name in ("dashboard", "transactions", "budgets", "analytics", "reports"):
        app = run_page(module_name, session)
        assert not app.exception, (module_name, [e.value for e in app.exception])


def test_add_transaction_form_saves_to_the_api(seeded, frontend, auth_headers):
    app = run_page("add_transaction", seeded)
    app.number_input[0].set_value(250.0)
    app.text_input[0].set_value("Evening chai")
    app.button[0].click()
    app.run()
    assert not app.exception, [e.value for e in app.exception]

    result = frontend.get(
        f"{API_PREFIX}/transactions", params={"search": "chai"}, headers=auth_headers
    ).json()
    assert result["total"] == 1
    assert result["items"][0]["amount"] == "250.00"


def test_expired_token_shows_login_again(frontend):
    app = run_page("dashboard", {"token": "garbage", "user": {"username": "x"}})
    assert not app.exception


def test_login_screen_rejects_bad_credentials_and_accepts_good_ones(frontend, auth_headers):
    app = AppTest.from_file(str(FRONTEND_DIR / "app.py"), default_timeout=30).run()
    assert not app.exception, [e.value for e in app.exception]
    assert [tab.label for tab in app.tabs] == ["Log in", "Create account"]

    app.text_input[0].set_value("alice")
    app.text_input[1].set_value("WrongPassword1")
    app.button[0].click()
    app.run()
    assert any("Incorrect username or password" in e.value for e in app.error)

    app.text_input[0].set_value("alice")
    app.text_input[1].set_value(DEFAULT_PASSWORD)
    app.button[0].click()
    app.run()
    assert not app.exception, [e.value for e in app.exception]
    assert app.session_state["token"]
    assert app.session_state["user"]["username"] == "alice"
