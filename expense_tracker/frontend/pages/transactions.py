"""Transaction history: search, filter, sort, edit and delete."""

import math
from datetime import date

import streamlit as st

from components.forms import PAYMENT_METHODS, transaction_form
from components.tables import transactions_table
from formatting import format_inr
from session import flash, get_client, guarded, show_flash

SORT_OPTIONS = {"Date": "transaction_date", "Amount": "amount", "Recently added": "created_at"}


@guarded
def render() -> None:
    show_flash()
    st.title("🧾 Transactions")
    client = get_client()
    categories = client.list_categories()
    category_labels = {c["id"]: f"{c['name']} ({c['type']})" for c in categories}

    with st.expander("Search and filters", expanded=True):
        row1 = st.columns(3)
        date_range = row1[0].date_input(
            "Date range", value=(), max_value=date.today(), key="tx_dates"
        )
        type_choice = row1[1].selectbox(
            "Type",
            [None, "expense", "income"],
            format_func=lambda v: "All" if v is None else v.title(),
            key="tx_type",
        )
        category_choice = row1[2].selectbox(
            "Category",
            [None, *category_labels],
            format_func=lambda v: "All" if v is None else category_labels[v],
            key="tx_category",
        )
        row2 = st.columns(4)
        method_choice = row2[0].selectbox(
            "Payment method",
            [None, *PAYMENT_METHODS],
            format_func=lambda v: "All" if v is None else v.replace("_", " ").title(),
            key="tx_method",
        )
        search = row2[1].text_input("Search description", key="tx_search")
        sort_label = row2[2].selectbox("Sort by", list(SORT_OPTIONS), key="tx_sort")
        descending = (
            row2[3]
            .selectbox("Order", ["Highest / newest first", "Lowest / oldest first"], key="tx_order")
            .startswith("Highest")
        )

    start_date = end_date = None
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date, end_date = date_range

    paging = st.columns([1, 1, 3])
    page_size = paging[0].selectbox("Rows per page", [10, 20, 50], index=1, key="tx_page_size")
    page = paging[1].number_input("Page", min_value=1, value=1, step=1, key="tx_page")

    def fetch(page_number: int) -> dict:
        return client.list_transactions(
            page=page_number,
            page_size=page_size,
            start_date=start_date,
            end_date=end_date,
            transaction_type=type_choice,
            category_id=category_choice,
            payment_method=method_choice,
            search=search.strip() or None,
            sort_by=SORT_OPTIONS[sort_label],
            order="desc" if descending else "asc",
        )

    result = fetch(int(page))
    pages = max(1, math.ceil(result["total"] / page_size))
    if int(page) > pages:
        result = fetch(pages)
    paging[2].caption(f"{result['total']} transaction(s) · page {min(int(page), pages)} of {pages}")

    items = result["items"]
    if not items:
        st.info("No transactions match your filters.")
        return
    st.dataframe(transactions_table(items), hide_index=True, width="stretch")

    st.subheader("Edit or delete")
    by_id = {item["id"]: item for item in items}
    selected_id = st.selectbox(
        "Choose a transaction from this page",
        list(by_id),
        format_func=lambda i: (
            f"{by_id[i]['transaction_date']} · {by_id[i]['description']} · "
            f"{format_inr(by_id[i]['amount'])}"
        ),
        key="tx_selected",
    )
    selected = by_id[selected_id]

    edit_tab, delete_tab = st.tabs(["✏️ Edit", "🗑️ Delete"])
    with edit_tab:
        payload = transaction_form(
            categories,
            key=f"edit_{selected_id}",
            defaults=selected,
            submit_label="Update transaction",
        )
        if payload:
            client.update_transaction(selected_id, payload)
            flash("Transaction updated.")
            st.rerun()
    with delete_tab:
        st.warning("Deleting a transaction cannot be undone.")
        confirmed = st.checkbox("Yes, delete this transaction", key=f"confirm_delete_{selected_id}")
        if st.button(
            "Delete transaction",
            type="primary",
            disabled=not confirmed,
            key=f"delete_{selected_id}",
        ):
            client.delete_transaction(selected_id)
            flash("Transaction deleted.")
            st.rerun()
