"""Tests for the frontend's pure helpers (no Streamlit needed)."""

from datetime import date
from decimal import Decimal

import pytest
import requests

from frontend.api_client import ApiClient, ApiError, _clean, parse_error
from frontend.formatting import format_inr, format_percent, group_indian, to_decimal


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0, "₹0.00"),
        ("999", "₹999.00"),
        ("1000", "₹1,000.00"),
        ("100000", "₹1,00,000.00"),
        ("1234567.5", "₹12,34,567.50"),
        ("123456789.126", "₹12,34,56,789.13"),
        (Decimal("-99999.999"), "-₹1,00,000.00"),
        (None, "₹0.00"),
        ("garbage", "₹0.00"),
    ],
)
def test_format_inr(value, expected):
    assert format_inr(value) == expected


def test_format_inr_without_decimals_and_percent():
    assert format_inr("1234567.89", decimals=0) == "₹12,34,568"
    assert format_percent("60") == "60.0%"
    assert group_indian("12345678") == "1,23,45,678"


def test_to_decimal():
    assert to_decimal("1.50") == Decimal("1.50")
    assert to_decimal("") == Decimal("0")


def test_clean_params_drops_empty_values_and_formats_dates():
    assert _clean({"a": None, "b": "", "c": 0, "d": date(2026, 1, 2)}) == {
        "c": 0,
        "d": "2026-01-02",
    }
    assert _clean(None) == {}


class FakeResponse:
    def __init__(self, status_code, payload=None, content=b""):
        self.status_code = status_code
        self._payload = payload
        self.content = content

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


def test_parse_error_with_validation_details():
    payload = {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Request validation failed",
            "details": [{"field": "amount", "message": "must be positive"}],
        }
    }
    error = parse_error(FakeResponse(422, payload))
    assert error.status_code == 422 and error.code == "VALIDATION_ERROR"
    assert "amount: must be positive" in error.message


def test_parse_error_with_non_json_body():
    assert parse_error(FakeResponse(502)).status_code == 502


def test_client_translates_connection_errors(monkeypatch):
    def boom(*args, **kwargs):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(requests, "request", boom)
    with pytest.raises(ApiError, match="Cannot reach the API"):
        ApiClient(base_url="http://nowhere/api/v1").me()


def test_client_sends_token_and_handles_204_and_raw(monkeypatch):
    seen = {}

    def fake(method, url, params=None, json=None, headers=None, timeout=None):
        seen.update(method=method, url=url, headers=headers, params=params)
        return FakeResponse(204) if method == "DELETE" else FakeResponse(200, {"ok": 1}, b"bytes")

    monkeypatch.setattr(requests, "request", fake)
    client = ApiClient(base_url="http://x/api/v1/", token="tok")
    assert client.delete_transaction(5) is None
    assert seen["url"] == "http://x/api/v1/transactions/5"
    assert seen["headers"] == {"Authorization": "Bearer tok"}
    assert client.export_csv(date(2026, 1, 1), None) == b"bytes"
    assert seen["params"] == {"start_date": "2026-01-01"}


def test_client_base_url_comes_from_environment(monkeypatch):
    monkeypatch.setenv("API_BASE_URL", "http://example.test/api/v1/")
    assert ApiClient().base_url == "http://example.test/api/v1"
