"""Dashboard: summary cards, charts, recent transactions and budget utilization."""

from datetime import date

import streamlit as st

from components import charts
from components.tables import transactions_table
from formatting import MONTH_NAMES, format_inr, format_percent, to_decimal
from session import get_client, guarded, show_flash


@guarded
def render() -> None:
    show_flash()
    st.title("📊 Dashboard")
    client = get_client()
    today = date.today()

    left, right, _ = st.columns([1, 1, 2])
    year = left.selectbox("Year", list(range(today.year, today.year - 6, -1)), key="dash_year")
    month = right.selectbox(
        "Month",
        list(range(0, 13)),
        index=today.month,
        format_func=lambda m: "Whole year" if m == 0 else MONTH_NAMES[m - 1],
        key="dash_month",
    )

    summary = client.summary(year=year, month=month or None)
    monthly = client.monthly(year)
    expense_categories = client.category_breakdown(year=year, month=month or None)

    period = f"{MONTH_NAMES[month - 1]} {year}" if month else str(year)
    st.caption(f"Showing **{period}**. Current balance is across all time.")

    cards = st.columns(4)
    cards[0].metric("Income", format_inr(summary["total_income"]))
    cards[1].metric("Expenses", format_inr(summary["total_expenses"]))
    cards[2].metric("Current balance", format_inr(summary["current_balance"]))
    cards[3].metric(
        "Savings",
        format_inr(summary["net_savings"]),
        delta=format_percent(summary["savings_rate"]) + " of income"
        if to_decimal(summary["total_income"]) > 0
        else None,
    )

    top = summary["highest_spending_category"]
    if top:
        st.info(
            f"Highest spending category: **{top['category_name']}** — "
            f"{format_inr(top['amount'])} ({format_percent(top['percentage'])} of expenses)"
        )

    chart_left, chart_right = st.columns(2)
    with chart_left:
        figure = charts.monthly_expense_bar(monthly, f"Monthly expenses, {year}")
        if figure:
            st.plotly_chart(figure, width="stretch")
        else:
            st.info("No expenses recorded for this year yet.")
    with chart_right:
        figure = charts.category_pie(expense_categories, f"Expenses by category, {period}")
        if figure:
            st.plotly_chart(figure, width="stretch")
        else:
            st.info("No expenses in this period.")

    table_left, table_right = st.columns(2)
    with table_left:
        st.subheader("Recent transactions")
        recent = client.list_transactions(page=1, page_size=5)["items"]
        if recent:
            st.dataframe(
                transactions_table(recent).drop(columns=["ID"]), hide_index=True, width="stretch"
            )
        else:
            st.info("No transactions yet. Add your first one from **Add Transaction**.")
    with table_right:
        st.subheader("Budget utilization")
        if month:
            budgets = client.list_budgets(month, year)
            figure = charts.budget_utilization_bar(budgets, f"Budgets, {period}")
            if figure:
                st.plotly_chart(figure, width="stretch")
            else:
                st.info("No budgets set for this month. Create one on the **Budgets** page.")
        else:
            st.info("Select a month to see budget utilization.")
