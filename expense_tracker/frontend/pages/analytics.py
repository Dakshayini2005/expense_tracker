"""Interactive analytics with date and category filters."""

from datetime import date

import streamlit as st

from components import charts
from components.tables import category_table, periodic_table
from session import get_client, guarded, show_flash


@guarded
def render() -> None:
    show_flash()
    st.title("📈 Analytics")
    client = get_client()
    today = date.today()

    categories = client.list_categories()
    labels = {c["id"]: f"{c['name']} ({c['type']})" for c in categories}

    cols = st.columns(4)
    start = cols[0].date_input(
        "From", value=date(today.year, 1, 1), max_value=today, key="an_start"
    )
    end = cols[1].date_input("To", value=today, max_value=today, key="an_end")
    category_id = cols[2].selectbox(
        "Category (trend charts)",
        [None, *labels],
        format_func=lambda v: "All categories" if v is None else labels[v],
        key="an_category",
    )
    granularity = cols[3].selectbox(
        "Group by", ["monthly", "weekly", "daily"], format_func=str.title, key="an_granularity"
    )

    if start > end:
        st.error("The start date must be on or before the end date.")
        return

    expense_breakdown = client.category_breakdown(
        start_date=start, end_date=end, transaction_type="expense"
    )
    income_breakdown = client.category_breakdown(
        start_date=start, end_date=end, transaction_type="income"
    )
    periodic = client.periodic(
        granularity=granularity, start_date=start, end_date=end, category_id=category_id
    )
    savings = client.savings(end.year)

    tab_categories, tab_trends, tab_savings, tab_table = st.tabs(
        ["Categories", "Income vs expenses", "Savings", "Summary table"]
    )

    with tab_categories:
        left, right = st.columns(2)
        with left:
            figure = charts.category_pie(expense_breakdown, "Expenses by category")
            st.plotly_chart(figure, width="stretch") if figure else st.info(
                "No expenses in this period."
            )
        with right:
            figure = charts.category_pie(income_breakdown, "Income by category")
            st.plotly_chart(figure, width="stretch") if figure else st.info(
                "No income in this period."
            )
        if expense_breakdown:
            st.subheader("Highest spending categories")
            st.dataframe(category_table(expense_breakdown), hide_index=True, width="stretch")

    with tab_trends:
        figure = charts.income_vs_expense(periodic, "period", f"Income vs expenses ({granularity})")
        st.plotly_chart(figure, width="stretch") if figure else st.info(
            "Nothing to show for these filters."
        )

    with tab_savings:
        figure = charts.savings_chart(savings, f"Savings trend, {end.year}")
        st.plotly_chart(figure, width="stretch") if figure else st.info(
            f"No activity in {end.year}."
        )

    with tab_table:
        if periodic:
            st.dataframe(periodic_table(periodic), hide_index=True, width="stretch")
        else:
            st.info("Nothing to show for these filters.")
