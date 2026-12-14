"""Monthly budgets with progress bars and overspending alerts."""

from datetime import date

import streamlit as st

from formatting import MONTH_NAMES, format_inr, format_percent, to_decimal
from session import flash, get_client, guarded, show_flash


def _render_budget(client, budget: dict) -> None:
    title = budget["category_name"] or "Overall monthly budget"
    utilization = float(to_decimal(budget["utilization_percent"]))

    st.markdown(f"#### {title}")
    st.progress(min(max(utilization / 100, 0.0), 1.0), text=f"{format_percent(utilization)} used")
    cols = st.columns(3)
    cols[0].metric("Budget", format_inr(budget["amount"]))
    cols[1].metric("Spent", format_inr(budget["spent"]))
    cols[2].metric("Remaining", format_inr(budget["remaining"]))

    if budget["is_overspent"]:
        over = abs(to_decimal(budget["remaining"]))
        st.error(f"Over budget by {format_inr(over)}.")
    elif utilization >= 80:
        st.warning("You have used more than 80% of this budget.")

    with st.expander("Edit or remove"):
        new_amount = st.number_input(
            "New amount (₹)",
            min_value=1.0,
            value=float(to_decimal(budget["amount"])),
            step=500.0,
            format="%.2f",
            key=f"budget_amount_{budget['id']}",
        )
        left, right = st.columns(2)
        if left.button("Update amount", key=f"budget_update_{budget['id']}"):
            client.update_budget(budget["id"], f"{new_amount:.2f}")
            flash("Budget updated.")
            st.rerun()
        if right.button("Delete budget", key=f"budget_delete_{budget['id']}"):
            client.delete_budget(budget["id"])
            flash("Budget deleted.")
            st.rerun()


@guarded
def render() -> None:
    show_flash()
    st.title("🎯 Budgets")
    client = get_client()
    today = date.today()

    left, right, _ = st.columns([1, 1, 2])
    year = left.selectbox(
        "Year", list(range(today.year + 1, today.year - 5, -1)), index=1, key="budget_year"
    )
    month = right.selectbox(
        "Month",
        list(range(1, 13)),
        index=today.month - 1,
        format_func=lambda m: MONTH_NAMES[m - 1],
        key="budget_month",
    )

    budgets = client.list_budgets(month, year)
    st.subheader(f"{MONTH_NAMES[month - 1]} {year}")

    if not budgets:
        st.info("No budgets for this month yet. Set one below.")
    for budget in budgets:
        with st.container(border=True):
            _render_budget(client, budget)

    st.subheader("Set a budget")
    expense_categories = client.list_categories("expense")
    names = {None: "Overall monthly budget", **{c["id"]: c["name"] for c in expense_categories}}
    with st.form("budget_form", clear_on_submit=True):
        target = st.selectbox("Budget for", list(names), format_func=lambda v: names[v])
        amount = st.number_input("Amount (₹)", min_value=0.0, value=0.0, step=500.0, format="%.2f")
        submitted = st.form_submit_button("Save budget", type="primary")
    if submitted:
        if amount <= 0:
            st.error("Budget amount must be greater than zero.")
        else:
            client.create_budget(target, f"{amount:.2f}", month, year)
            flash(f"Budget saved for {MONTH_NAMES[month - 1]} {year}.")
            st.rerun()
