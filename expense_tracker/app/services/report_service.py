"""CSV and Excel report generation."""

from datetime import date

from app.core.exceptions import BusinessRuleError
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.analytics import Granularity
from app.services.analytics_service import (
    build_period_series,
    build_summary,
    category_totals,
    filter_rows,
    to_frame,
)
from app.utils.export_utils import Sheet, build_csv, build_excel

EXPENSE = "expense"


class ReportService:
    """Build downloadable reports for a custom date range."""

    def __init__(self, transactions: TransactionRepository) -> None:
        self._transactions = transactions

    def _load(self, user_id: int, start: date | None, end: date | None):
        if start and end and start > end:
            raise BusinessRuleError("start_date must be on or before end_date")
        return self._transactions.list_rows(user_id, start, end)

    @staticmethod
    def _transaction_table(rows):
        headers = ["Date", "Type", "Category", "Description", "Payment Method", "Amount (INR)"]
        data = [
            [
                row.transaction_date.isoformat(),
                row.transaction_type,
                row.category_name,
                row.description,
                row.payment_method,
                row.amount,
            ]
            for row in rows
        ]
        return headers, data

    def export_csv(self, user_id: int, start: date | None, end: date | None) -> bytes:
        """All transactions in the range as CSV."""
        rows = self._load(user_id, start, end)
        headers, data = self._transaction_table(rows)
        return build_csv(headers, [[*row[:-1], f"{row[-1]:.2f}"] for row in data])

    def export_excel(self, user_id: int, start: date | None, end: date | None) -> bytes:
        """A workbook with summary, transactions, category-wise and monthly sheets."""
        rows = self._load(user_id, start, end)
        summary = build_summary(rows, start, end)
        frame = to_frame(rows)

        top = summary.highest_spending_category
        summary_rows = [
            ["Period start", start.isoformat() if start else "All time"],
            ["Period end", end.isoformat() if end else "All time"],
            ["Total income", summary.total_income],
            ["Total expenses", summary.total_expenses],
            ["Net savings", summary.net_savings],
            ["Savings rate (%)", summary.savings_rate],
            ["Transactions", summary.transaction_count],
            ["Highest spending category", top.category_name if top else "-"],
        ]
        headers, data = self._transaction_table(filter_rows(rows, start, end))

        category_rows = [
            [item.category_name, item.amount, item.percentage]
            for item in category_totals(frame, EXPENSE)
        ]
        monthly_rows = [
            [point.period, point.income, point.expenses, point.net]
            for point in build_period_series(rows, Granularity.MONTHLY)
        ]

        return build_excel(
            [
                Sheet("Summary", ["Metric", "Value"], summary_rows, money_columns=()),
                Sheet("Transactions", headers, data, money_columns=(5,)),
                Sheet(
                    "By Category",
                    ["Category", "Expenses (INR)", "Share (%)"],
                    category_rows,
                    money_columns=(1,),
                ),
                Sheet(
                    "Monthly",
                    ["Month", "Income (INR)", "Expenses (INR)", "Net (INR)"],
                    monthly_rows,
                    money_columns=(1, 2, 3),
                ),
            ]
        )
