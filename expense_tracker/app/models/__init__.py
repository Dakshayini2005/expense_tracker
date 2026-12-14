"""Import all models so they register themselves on ``Base.metadata``."""

from app.models.base import Base
from app.models.budget import Budget
from app.models.category import Category
from app.models.transaction import Transaction
from app.models.user import User

__all__ = ["Base", "Budget", "Category", "Transaction", "User"]
