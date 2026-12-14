"""Verify configuration and database connectivity.

Run from the project root:  python -m scripts.check_setup
"""

import sys

from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.core.database import engine


def main() -> int:
    """Run the checks and return a process exit code."""
    settings = get_settings()
    print(f"Environment      : {settings.environment}")
    print(f"Database URL     : {engine.url.render_as_string(hide_password=True)}")

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            print("Connection       : OK")

            if settings.is_sqlite:
                foreign_keys = connection.execute(text("PRAGMA foreign_keys")).scalar_one()
                print(f"SQLite FK checks : {'ON' if foreign_keys == 1 else 'OFF'}")
                if foreign_keys != 1:
                    return 1

            tables = set(inspect(connection).get_table_names())
            expected = {"users", "categories", "transactions", "budgets"}
            missing = expected - tables
            if missing:
                print(f"Tables           : MISSING {sorted(missing)} -> run: alembic upgrade head")
                return 1
            print("Tables           : OK")
    except SQLAlchemyError as exc:
        print(f"Connection       : FAILED ({exc.__class__.__name__})")
        return 1

    print("Setup check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
