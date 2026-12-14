"""Category/transaction consistency rule."""

from types import SimpleNamespace

import pytest

from app.core.exceptions import BusinessRuleError
from app.services.auth_service import build_default_categories
from app.services.transaction_service import validate_category_matches_type


def test_matching_type_is_accepted():
    validate_category_matches_type(SimpleNamespace(name="Food", type="expense"), "expense")
    validate_category_matches_type(SimpleNamespace(name="Salary", type="income"), "income")


def test_mismatched_type_is_rejected():
    with pytest.raises(BusinessRuleError) as error:
        validate_category_matches_type(SimpleNamespace(name="Salary", type="income"), "expense")
    assert "Salary" in error.value.message


def test_default_categories_match_the_requirements():
    categories = build_default_categories(user_id=1)
    expense = [c.name for c in categories if c.type == "expense"]
    income = [c.name for c in categories if c.type == "income"]
    assert expense == [
        "Food",
        "Transportation",
        "Shopping",
        "Education",
        "Healthcare",
        "Entertainment",
        "Bills",
        "Rent",
        "Travel",
        "Others",
    ]
    assert income == ["Salary", "Freelancing", "Business", "Investments", "Gifts", "Others"]
