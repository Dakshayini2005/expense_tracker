"""Enumerations shared by models, schemas and services."""

from enum import StrEnum


class TransactionType(StrEnum):
    """Whether money came in or went out."""

    INCOME = "income"
    EXPENSE = "expense"


class PaymentMethod(StrEnum):
    """How a transaction was paid or received."""

    CASH = "cash"
    UPI = "upi"
    CARD = "card"
    NET_BANKING = "net_banking"
    OTHER = "other"
