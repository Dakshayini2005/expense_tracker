"""The ONLY place where the frontend talks to the backend (plain HTTP via ``requests``).

This module deliberately has no Streamlit imports, so it is easy to test.
"""

import os
from datetime import date
from typing import Any

import requests

DEFAULT_BASE_URL = "http://localhost:8000/api/v1"


class ApiError(Exception):
    """Raised when the API returns an error or cannot be reached."""

    def __init__(self, message: str, status_code: int | None = None, code: str | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def _clean(params: dict[str, Any] | None) -> dict[str, Any]:
    """Drop empty values and turn dates into ISO strings."""
    cleaned: dict[str, Any] = {}
    for key, value in (params or {}).items():
        if value is None or value == "":
            continue
        cleaned[key] = value.isoformat() if isinstance(value, date) else value
    return cleaned


def parse_error(response: requests.Response) -> ApiError:
    """Turn an error response into an ApiError with a readable message."""
    try:
        error = response.json()["error"]
        message = error.get("message") or "Request failed"
        details = error.get("details")
        if isinstance(details, list) and details:
            problems = "; ".join(f"{item['field']}: {item['message']}" for item in details)
            message = f"{message} ({problems})"
        return ApiError(message, response.status_code, error.get("code"))
    except (ValueError, KeyError, TypeError, AttributeError):
        return ApiError(
            f"Unexpected server response ({response.status_code})", response.status_code
        )


class ApiClient:
    """Thin wrapper around the Expense Tracker REST API."""

    def __init__(self, base_url: str | None = None, token: str | None = None, timeout: int = 30):
        self.base_url = (base_url or os.environ.get("API_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.token = token
        self.timeout = timeout

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: Any = None,
        raw: bool = False,
    ) -> Any:
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        try:
            response = requests.request(
                method,
                f"{self.base_url}{path}",
                params=_clean(params),
                json=json,
                headers=headers,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise ApiError(
                f"Cannot reach the API at {self.base_url}. Is the backend running?"
            ) from exc

        if response.status_code >= 400:
            raise parse_error(response)
        if response.status_code == 204:
            return None
        return response.content if raw else response.json()

    # --- authentication -------------------------------------------------------------------
    def register(self, username: str, email: str, password: str) -> dict:
        return self._request(
            "POST",
            "/auth/register",
            json={"username": username, "email": email, "password": password},
        )

    def login(self, username: str, password: str) -> str:
        data = self._request(
            "POST", "/auth/login", json={"username": username, "password": password}
        )
        self.token = data["access_token"]
        return self.token

    def me(self) -> dict:
        return self._request("GET", "/auth/me")

    # --- categories -----------------------------------------------------------------------
    def list_categories(self, category_type: str | None = None) -> list[dict]:
        return self._request("GET", "/categories", params={"type": category_type})

    def create_category(self, name: str, category_type: str, description: str | None) -> dict:
        return self._request(
            "POST",
            "/categories",
            json={"name": name, "type": category_type, "description": description or None},
        )

    def update_category(self, category_id: int, payload: dict) -> dict:
        return self._request("PUT", f"/categories/{category_id}", json=payload)

    def delete_category(self, category_id: int) -> None:
        self._request("DELETE", f"/categories/{category_id}")

    # --- transactions ---------------------------------------------------------------------
    def list_transactions(self, **params: Any) -> dict:
        return self._request("GET", "/transactions", params=params)

    def create_transaction(self, payload: dict) -> dict:
        return self._request("POST", "/transactions", json=payload)

    def update_transaction(self, transaction_id: int, payload: dict) -> dict:
        return self._request("PUT", f"/transactions/{transaction_id}", json=payload)

    def delete_transaction(self, transaction_id: int) -> None:
        self._request("DELETE", f"/transactions/{transaction_id}")

    # --- budgets --------------------------------------------------------------------------
    def list_budgets(self, month: int, year: int) -> list[dict]:
        return self._request("GET", "/budgets", params={"month": month, "year": year})

    def create_budget(self, category_id: int | None, amount: str, month: int, year: int) -> dict:
        return self._request(
            "POST",
            "/budgets",
            json={"category_id": category_id, "amount": amount, "month": month, "year": year},
        )

    def update_budget(self, budget_id: int, amount: str) -> dict:
        return self._request("PUT", f"/budgets/{budget_id}", json={"amount": amount})

    def delete_budget(self, budget_id: int) -> None:
        self._request("DELETE", f"/budgets/{budget_id}")

    # --- analytics ------------------------------------------------------------------------
    def summary(self, **params: Any) -> dict:
        return self._request("GET", "/analytics/summary", params=params)

    def monthly(self, year: int, category_id: int | None = None) -> list[dict]:
        return self._request(
            "GET", "/analytics/monthly", params={"year": year, "category_id": category_id}
        )

    def category_breakdown(self, **params: Any) -> list[dict]:
        return self._request("GET", "/analytics/categories", params=params)

    def savings(self, year: int) -> list[dict]:
        return self._request("GET", "/analytics/savings", params={"year": year})

    def periodic(self, **params: Any) -> list[dict]:
        return self._request("GET", "/analytics/periodic", params=params)

    # --- reports --------------------------------------------------------------------------
    def export_csv(self, start_date: date | None, end_date: date | None) -> bytes:
        params = {"start_date": start_date, "end_date": end_date}
        return self._request("GET", "/reports/export/csv", params=params, raw=True)

    def export_excel(self, start_date: date | None, end_date: date | None) -> bytes:
        params = {"start_date": start_date, "end_date": end_date}
        return self._request("GET", "/reports/export/excel", params=params, raw=True)
