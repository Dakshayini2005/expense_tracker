"""Create a demo account with six months of realistic sample data.

Run from the project root (after ``alembic upgrade head``):

    python -m scripts.seed_demo_data

Log in afterwards with  username: demo   password: Demo@12345
"""

import random
from datetime import date
from decimal import Decimal

from app.core.database import SessionLocal
from app.repositories.budget_repository import BudgetRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository
from app.repositories.user_repository import UserRepository
from app.schemas.budget import BudgetCreate
from app.schemas.transaction import TransactionCreate
from app.schemas.user import UserCreate
from app.services.auth_service import AuthService
from app.services.budget_service import BudgetService
from app.services.transaction_service import TransactionService
from app.utils.date_utils import month_bounds

DEMO_USERNAME = "demo"
DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "Demo@12345"

# (category, min, max, how many times per month, payment method)
EXPENSE_PLAN = [
    ("Rent", 12000, 12000, 1, "net_banking"),
    ("Bills", 800, 2500, 3, "upi"),
    ("Food", 120, 900, 14, "upi"),
    ("Transportation", 60, 600, 8, "cash"),
    ("Shopping", 500, 4500, 3, "card"),
    ("Entertainment", 200, 1200, 3, "card"),
    ("Healthcare", 300, 1800, 1, "cash"),
    ("Education", 500, 2500, 1, "net_banking"),
]


def months_back(count: int) -> list[tuple[int, int]]:
    """Return (year, month) pairs for the last ``count`` months, oldest first."""
    today = date.today()
    pairs = []
    year, month = today.year, today.month
    for _ in range(count):
        pairs.append((year, month))
        month -= 1
        if month == 0:
            year, month = year - 1, 12
    return list(reversed(pairs))


def main() -> None:
    """Create the demo user, transactions and budgets."""
    rng = random.Random(42)
    with SessionLocal() as session:
        users = UserRepository(session)
        categories = CategoryRepository(session)
        transactions = TransactionRepository(session)

        if users.get_by_username(DEMO_USERNAME):
            print("Demo user already exists - nothing to do.")
            return

        user = AuthService(users, categories).register(
            UserCreate(username=DEMO_USERNAME, email=DEMO_EMAIL, password=DEMO_PASSWORD)
        )
        by_name = {(c.type, c.name): c.id for c in categories.list_for_user(user.id)}
        transaction_service = TransactionService(transactions, categories)
        budget_service = BudgetService(BudgetRepository(session), categories, transactions)

        today = date.today()
        for year, month in months_back(6):
            first, last = month_bounds(year, month)
            last_day = min(last, today)

            def random_day(first=first, last_day=last_day) -> date:
                return date.fromordinal(rng.randint(first.toordinal(), last_day.toordinal()))

            salary_day = min(date(year, month, 1), today)
            transaction_service.create(
                user.id,
                TransactionCreate(
                    amount=Decimal("65000"),
                    category_id=by_name[("income", "Salary")],
                    transaction_type="income",
                    description="Monthly salary",
                    transaction_date=salary_day,
                    payment_method="net_banking",
                ),
            )
            if rng.random() < 0.6:
                transaction_service.create(
                    user.id,
                    TransactionCreate(
                        amount=Decimal(rng.randrange(3000, 15000, 500)),
                        category_id=by_name[("income", "Freelancing")],
                        transaction_type="income",
                        description="Freelance project",
                        transaction_date=random_day(),
                        payment_method="upi",
                    ),
                )

            for name, low, high, times, method in EXPENSE_PLAN:
                for _ in range(times):
                    amount = Decimal(rng.randint(low, high))
                    transaction_service.create(
                        user.id,
                        TransactionCreate(
                            amount=amount,
                            category_id=by_name[("expense", name)],
                            transaction_type="expense",
                            description=f"{name} expense",
                            transaction_date=random_day(),
                            payment_method=method,
                        ),
                    )

            budget_service.create(
                user.id, BudgetCreate(amount=Decimal("45000"), month=month, year=year)
            )
            budget_service.create(
                user.id,
                BudgetCreate(
                    category_id=by_name[("expense", "Food")],
                    amount=Decimal("6000"),
                    month=month,
                    year=year,
                ),
            )

    print(
        f"Demo data created. Log in with username '{DEMO_USERNAME}' / password '{DEMO_PASSWORD}'."
    )


if __name__ == "__main__":
    main()
