"""Add a new income or expense."""

import streamlit as st

from components.forms import transaction_form
from formatting import format_inr, to_decimal
from session import flash, get_client, guarded, show_flash


@guarded
def render() -> None:
    show_flash()
    st.title("➕ Add Transaction")
    client = get_client()
    categories = client.list_categories()

    payload = transaction_form(categories, key="add_transaction")
    if payload:
        created = client.create_transaction(payload)
        flash(
            f"Saved {created['transaction_type']} of {format_inr(to_decimal(created['amount']))} "
            f"in {created['category_name']}."
        )
        st.rerun()
