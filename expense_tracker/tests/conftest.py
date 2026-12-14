"""Shared pytest fixtures.

Every test gets a brand-new in-memory SQLite database, so tests never affect
each other or your real data.
"""

import os

# Must be set before the application modules are imported.
os.environ.setdefault("SECRET_KEY", "test-secret-key-that-is-at-least-32-characters-long")
os.environ.setdefault("ENVIRONMENT", "testing")
os.environ.setdefault("DATABASE_URL", "sqlite://")

from collections.abc import Generator  # noqa: E402

import pytest  # noqa: E402
from argon2 import PasswordHasher  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, event  # noqa: E402
from sqlalchemy.engine import Engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core.database import enable_sqlite_foreign_keys, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402

DEFAULT_PASSWORD = "Str0ngPassw0rd"


@pytest.fixture(autouse=True)
def fast_password_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Use cheap Argon2 settings in tests so registrations are fast."""
    monkeypatch.setattr(
        "app.core.security._password_hasher",
        PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1),
    )


@pytest.fixture
def engine() -> Generator[Engine, None, None]:
    """A fresh in-memory SQLite engine with foreign keys enforced."""
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    event.listen(test_engine, "connect", enable_sqlite_foreign_keys)
    Base.metadata.create_all(test_engine)
    yield test_engine
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


@pytest.fixture
def db_session(engine: Engine) -> Generator[Session, None, None]:
    """A SQLAlchemy session bound to the test database."""
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()
    yield session
    session.close()


@pytest.fixture
def client(engine: Engine) -> Generator[TestClient, None, None]:
    """A test client whose API talks to the test database."""
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db() -> Generator[Session, None, None]:
        session = factory()
        try:
            yield session
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register_and_login(client: TestClient, username: str) -> dict[str, str]:
    """Register a user and return ready-to-use authorization headers."""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": DEFAULT_PASSWORD,
        },
    )
    assert response.status_code == 201, response.text
    login = client.post(
        "/api/v1/auth/login", json={"username": username, "password": DEFAULT_PASSWORD}
    )
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    """Headers for a logged-in user named 'alice'."""
    return register_and_login(client, "alice")


@pytest.fixture
def other_headers(client: TestClient) -> dict[str, str]:
    """Headers for a second logged-in user named 'bob'."""
    return register_and_login(client, "bob")


@pytest.fixture
def categories(client: TestClient, auth_headers: dict[str, str]) -> dict[str, int]:
    """Alice's default categories as ``{"expense:Food": id, "income:Salary": id, ...}``."""
    response = client.get("/api/v1/categories", headers=auth_headers)
    return {f"{item['type']}:{item['name']}": item["id"] for item in response.json()}
