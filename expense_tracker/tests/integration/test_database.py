"""Database-level tests: constraints, foreign keys, relationships and migrations."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.models import Budget, Category, Transaction, User

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def make_user(session, name="dave") -> User:
    user = User(username=name, email=f"{name}@example.com", password_hash="x")
    session.add(user)
    session.flush()
    return user


def make_category(session, user, name="Food", kind="expense") -> Category:
    category = Category(user_id=user.id, name=name, type=kind)
    session.add(category)
    session.flush()
    return category


def make_transaction(session, user, category, amount="10.00", **overrides) -> Transaction:
    values = {
        "user_id": user.id,
        "category_id": category.id,
        "amount": Decimal(amount),
        "transaction_type": "expense",
        "description": "test",
        "transaction_date": date(2026, 1, 1),
        "payment_method": "cash",
    }
    values.update(overrides)
    transaction = Transaction(**values)
    session.add(transaction)
    session.flush()
    return transaction


def test_sqlite_foreign_keys_are_enforced(db_session):
    assert db_session.execute(text("PRAGMA foreign_keys")).scalar_one() == 1


def test_timestamps_are_set_automatically(db_session):
    user = make_user(db_session)
    assert user.created_at is not None and user.updated_at is not None


def test_relationships_work_both_ways(db_session):
    user = make_user(db_session)
    category = make_category(db_session, user)
    transaction = make_transaction(db_session, user, category)
    db_session.commit()
    db_session.expire_all()
    assert transaction.category.name == "Food"
    assert transaction.category_name == "Food"
    assert [item.id for item in category.transactions] == [transaction.id]
    assert [item.name for item in user.categories] == ["Food"]


def test_amount_must_be_positive(db_session):
    user = make_user(db_session)
    category = make_category(db_session, user)
    with pytest.raises(IntegrityError):
        make_transaction(db_session, user, category, amount="0")


def test_invalid_type_is_rejected(db_session):
    user = make_user(db_session)
    with pytest.raises(IntegrityError):
        make_category(db_session, user, kind="neither")


def test_category_in_use_cannot_be_deleted(db_session):
    user = make_user(db_session)
    category = make_category(db_session, user)
    make_transaction(db_session, user, category)
    db_session.commit()
    with pytest.raises(IntegrityError):
        db_session.execute(text("DELETE FROM categories"))


def test_duplicate_category_per_user_is_rejected(db_session):
    user = make_user(db_session)
    make_category(db_session, user)
    with pytest.raises(IntegrityError):
        make_category(db_session, user)


def test_only_one_overall_budget_per_month(db_session):
    user = make_user(db_session)
    db_session.add(Budget(user_id=user.id, amount=Decimal("100"), month=1, year=2026))
    db_session.flush()
    db_session.add(Budget(user_id=user.id, amount=Decimal("200"), month=1, year=2026))
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_budget_month_and_amount_constraints(db_session):
    user = make_user(db_session)
    db_session.add(Budget(user_id=user.id, amount=Decimal("100"), month=13, year=2026))
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_deleting_a_user_removes_their_data(db_session):
    user = make_user(db_session)
    category = make_category(db_session, user)
    make_transaction(db_session, user, category)
    db_session.commit()
    db_session.delete(user)
    db_session.commit()
    assert db_session.execute(text("SELECT COUNT(*) FROM transactions")).scalar_one() == 0
    assert db_session.execute(text("SELECT COUNT(*) FROM categories")).scalar_one() == 0


def test_migrations_apply_and_match_the_models(tmp_path, monkeypatch):
    """`alembic upgrade head` builds the schema, and `alembic check` finds no drift."""
    database_file = tmp_path / "migration_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_file}")
    get_settings.cache_clear()
    try:
        config = Config(str(PROJECT_ROOT / "alembic.ini"))
        config.set_main_option("script_location", str(PROJECT_ROOT / "migrations"))

        command.upgrade(config, "head")
        engine = create_engine(f"sqlite:///{database_file}")
        tables = set(inspect(engine).get_table_names())
        assert {"users", "categories", "transactions", "budgets", "alembic_version"} <= tables
        engine.dispose()

        command.check(config)  # raises if the models and migrations disagree

        command.downgrade(config, "base")
        engine = create_engine(f"sqlite:///{database_file}")
        assert set(inspect(engine).get_table_names()) == {"alembic_version"}
        engine.dispose()
    finally:
        get_settings.cache_clear()
