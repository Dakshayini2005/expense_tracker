"""Display helpers: Indian Rupee formatting and number parsing. No Streamlit imports."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

MONTH_NAMES = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


def to_decimal(value: Any) -> Decimal:
    """Convert API values (strings, numbers, None) to Decimal safely."""
    if value is None or value == "":
        return Decimal("0")
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return Decimal("0")


def group_indian(digits: str) -> str:
    """Group a string of digits the Indian way: 1234567 -> 12,34,567."""
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join([*groups, tail])


def format_inr(value: Any, decimals: int = 2) -> str:
    """Format a number as Indian Rupees, e.g. ``₹12,34,567.50``."""
    amount = to_decimal(value)
    negative = amount < 0
    quantum = Decimal(1).scaleb(-decimals)
    amount = abs(amount).quantize(quantum, rounding=ROUND_HALF_UP)
    whole, _, fraction = f"{amount:f}".partition(".")
    text = f"₹{group_indian(whole)}"
    if decimals > 0:
        text += f".{fraction.ljust(decimals, '0')}"
    return f"-{text}" if negative else text


def format_percent(value: Any) -> str:
    """Format a percentage with one decimal place."""
    return f"{to_decimal(value):.1f}%"
