"""Helpers that turn API data into tidy tables for display."""

import pandas as pd

from formatting import format_inr, format_percent


def _label(value: str) -> str:
    return value.replace("_", " ").title()


def transactions_table(items: list[dict]) -> pd.DataFrame:
    """Transactions as a display-ready DataFrame."""
    return pd.DataFrame(
        [
            {
                "ID": item["id"],
                "Date": item["transaction_date"],
                "Type": item["transaction_type"].title(),
                "Category": item["category_name"],
                "Description": item["description"],
                "Payment": _label(item["payment_method"]),
                "Amount": format_inr(item["amount"]),
            }
            for item in items
        ],
        columns=["ID", "Date", "Type", "Category", "Description", "Payment", "Amount"],
    )


def periodic_table(points: list[dict]) -> pd.DataFrame:
    """Daily/weekly/monthly summary rows."""
    return pd.DataFrame(
        [
            {
                "Period": point["period"],
                "Income": format_inr(point["income"]),
                "Expenses": format_inr(point["expenses"]),
                "Net": format_inr(point["net"]),
            }
            for point in points
        ],
        columns=["Period", "Income", "Expenses", "Net"],
    )


def category_table(items: list[dict]) -> pd.DataFrame:
    """Category breakdown rows."""
    return pd.DataFrame(
        [
            {
                "Category": item["category_name"],
                "Amount": format_inr(item["amount"]),
                "Share": format_percent(item["percentage"]),
            }
            for item in items
        ],
        columns=["Category", "Amount", "Share"],
    )
