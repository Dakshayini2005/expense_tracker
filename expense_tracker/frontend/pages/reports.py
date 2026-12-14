"""Export reports as CSV or Excel."""

from datetime import date

import streamlit as st

from components.tables import category_table, periodic_table
from formatting import format_inr, format_percent
from session import get_client, guarded, show_flash


@guarded
def render() -> None:
    show_flash()
    st.title("📄 Reports")
    client = get_client()
    today = date.today()

    all_time = st.checkbox("All time", value=False, key="report_all_time")
    start = end = None
    if not all_time:
        cols = st.columns(2)
        start = cols[0].date_input(
            "From", value=date(today.year, today.month, 1), max_value=today, key="report_start"
        )
        end = cols[1].date_input("To", value=today, max_value=today, key="report_end")
        if start > end:
            st.error("The start date must be on or before the end date.")
            return

    summary = client.summary(start_date=start, end_date=end)
    cards = st.columns(4)
    cards[0].metric("Income", format_inr(summary["total_income"]))
    cards[1].metric("Expenses", format_inr(summary["total_expenses"]))
    cards[2].metric("Savings", format_inr(summary["net_savings"]))
    cards[3].metric("Savings rate", format_percent(summary["savings_rate"]))

    with st.expander("Monthly expense report"):
        monthly = client.periodic(granularity="monthly", start_date=start, end_date=end)
        st.dataframe(
            periodic_table(monthly), hide_index=True, width="stretch"
        ) if monthly else st.info("No data in this period.")
    with st.expander("Category-wise report"):
        breakdown = client.category_breakdown(start_date=start, end_date=end)
        st.dataframe(
            category_table(breakdown), hide_index=True, width="stretch"
        ) if breakdown else st.info("No expenses in this period.")

    st.subheader("Download")
    st.caption("CSV has every transaction. Excel adds summary, category-wise and monthly sheets.")
    period_key = f"{start}_{end}"
    if st.button("Prepare downloads", type="primary", key="prepare_reports"):
        st.session_state["report_files"] = {
            "key": period_key,
            "csv": client.export_csv(start, end),
            "excel": client.export_excel(start, end),
        }

    files = st.session_state.get("report_files")
    if files and files["key"] == period_key:
        suffix = "all-time" if all_time else f"{start}_to_{end}"
        cols = st.columns(2)
        cols[0].download_button(
            "⬇️ Download CSV",
            files["csv"],
            file_name=f"transactions_{suffix}.csv",
            mime="text/csv",
            width="stretch",
        )
        cols[1].download_button(
            "⬇️ Download Excel",
            files["excel"],
            file_name=f"expense_report_{suffix}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
        )
    elif files:
        st.info("The date range changed. Click **Prepare downloads** again.")
