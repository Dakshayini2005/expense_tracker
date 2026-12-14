"""Validation rules of the request schemas."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.models.enums import PaymentMethod, TransactionType
from app.schemas.budget import BudgetCreate
from app.schemas.category import CategoryCreate, CategoryUpdate
from app.schemas.transaction import TransactionCreate, TransactionFilterParams, TransactionUpdate
from app.schemas.user import UserCreate


def tx(**overrides):
    data = {
        "amount": "100.00",
        "category_id": 1,
        "transaction_type": "expense",
        "description": "Lunch",
        "transaction_date": date.today(),
    }
    data.update(overrides)
    return data


def test_valid_transaction_uses_decimal_and_defaults():
    parsed = TransactionCreate(**tx(amount="99.99"))
    assert parsed.amount == Decimal("99.99")
    assert isinstance(parsed.amount, Decimal)
    assert parsed.payment_method is PaymentMethod.OTHER
    assert parsed.transaction_type is TransactionType.EXPENSE


@pytest.mark.parametrize("amount", ["0", "-1", "1.234", "1000000000000", "abc", None])
def test_invalid_amounts(amount):
    with pytest.raises(ValidationError):
        TransactionCreate(**tx(amount=amount))


@pytest.mark.parametrize(
    "field", ["amount", "category_id", "transaction_type", "description", "transaction_date"]
)
def test_missing_required_fields(field):
    data = tx()
    del data[field]
    with pytest.raises(ValidationError):
        TransactionCreate(**data)


def test_description_is_trimmed_and_cannot_be_blank():
    assert TransactionCreate(**tx(description="  Tea  ")).description == "Tea"
    with pytest.raises(ValidationError):
        TransactionCreate(**tx(description="   "))


def test_transaction_date_rules():
    with pytest.raises(ValidationError):
        TransactionCreate(**tx(transaction_date=date.today() + timedelta(days=10)))
    with pytest.raises(ValidationError):
        TransactionCreate(**tx(transaction_date=date(1999, 12, 31)))
    TransactionCreate(**tx(transaction_date=date.today() + timedelta(days=1)))  # timezone slack


def test_transaction_update_rules():
    assert TransactionUpdate(amount="5").amount == Decimal("5")
    with pytest.raises(ValidationError):
        TransactionUpdate()
    with pytest.raises(ValidationError):
        TransactionUpdate(amount=None)


def test_filter_params_range_and_limits():
    with pytest.raises(ValidationError):
        TransactionFilterParams(start_date=date(2026, 2, 1), end_date=date(2026, 1, 1))
    with pytest.raises(ValidationError):
        TransactionFilterParams(page=0)
    with pytest.raises(ValidationError):
        TransactionFilterParams(page_size=101)
    assert TransactionFilterParams().page_size == 20


def test_user_create_rules():
    user = UserCreate(username="Dak_1", email="Dak@Example.com", password="abcdefg1")
    assert (user.username, user.email) == ("dak_1", "dak@example.com")
    for bad in (
        {"username": "ab"},
        {"username": "has space"},
        {"email": "nope"},
        {"password": "short1"},
        {"password": "nodigitshere"},
        {"password": "12345678"},
    ):
        data = {"username": "dak", "email": "dak@example.com", "password": "abcdefg1", **bad}
        with pytest.raises(ValidationError):
            UserCreate(**data)


def test_category_validation():
    assert CategoryCreate(name="  Pets ", type="expense").name == "Pets"
    with pytest.raises(ValidationError):
        CategoryCreate(name="", type="expense")
    with pytest.raises(ValidationError):
        CategoryCreate(name="x" * 101, type="expense")
    with pytest.raises(ValidationError):
        CategoryCreate(name="Pets", type="other")
    with pytest.raises(ValidationError):
        CategoryUpdate()
    with pytest.raises(ValidationError):
        CategoryUpdate(name=None)
    assert CategoryUpdate(description=None).description is None


def test_budget_validation():
    assert BudgetCreate(amount="20000", month=3, year=2026).category_id is None
    for bad in ({"amount": "0"}, {"month": 0}, {"month": 13}, {"year": 1999}, {"category_id": 0}):
        with pytest.raises(ValidationError):
            BudgetCreate(**{"amount": "100", "month": 3, "year": 2026, **bad})
