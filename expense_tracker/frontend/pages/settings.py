"""Settings: profile and category management."""

import pandas as pd
import streamlit as st

from components.forms import category_form
from session import flash, get_client, guarded, show_flash


def _categories_frame(items: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Name": item["name"],
                "Type": item["type"].title(),
                "Description": item["description"] or "",
            }
            for item in items
        ],
        columns=["Name", "Type", "Description"],
    )


@guarded
def render() -> None:
    show_flash()
    st.title("⚙️ Settings")
    client = get_client()

    profile_tab, categories_tab, about_tab = st.tabs(["Profile", "Categories", "About"])

    with profile_tab:
        user = client.me()
        st.markdown(f"**Username:** {user['username']}")
        st.markdown(f"**Email:** {user['email']}")
        st.markdown(f"**Member since:** {user['created_at'][:10]}")

    with categories_tab:
        categories = client.list_categories()
        expense_tab, income_tab = st.tabs(["Expense categories", "Income categories"])
        with expense_tab:
            st.dataframe(
                _categories_frame([c for c in categories if c["type"] == "expense"]),
                hide_index=True,
                width="stretch",
            )
        with income_tab:
            st.dataframe(
                _categories_frame([c for c in categories if c["type"] == "income"]),
                hide_index=True,
                width="stretch",
            )

        st.subheader("Add a custom category")
        payload = category_form()
        if payload:
            client.create_category(payload["name"], payload["type"], payload["description"])
            flash(f"Category '{payload['name']}' added.")
            st.rerun()

        st.subheader("Edit or delete a category")
        by_id = {c["id"]: c for c in categories}
        selected_id = st.selectbox(
            "Category",
            list(by_id),
            format_func=lambda i: f"{by_id[i]['name']} ({by_id[i]['type']})",
            key="settings_category",
        )
        selected = by_id[selected_id]
        with st.form(f"edit_category_{selected_id}"):
            new_name = st.text_input("Name", value=selected["name"], max_chars=100)
            new_description = st.text_input(
                "Description", value=selected["description"] or "", max_chars=255
            )
            save = st.form_submit_button("Save changes")
        if save:
            if not new_name.strip():
                st.error("The name cannot be empty.")
            else:
                client.update_category(
                    selected_id,
                    {"name": new_name.strip(), "description": new_description.strip() or None},
                )
                flash("Category updated.")
                st.rerun()

        st.caption("Categories used by transactions cannot be deleted.")
        if st.button("Delete this category", key=f"delete_category_{selected_id}"):
            client.delete_category(selected_id)
            flash("Category deleted.")
            st.rerun()

    with about_tab:
        st.markdown(
            "**Personal Expense Tracker** — FastAPI backend, Streamlit frontend. "
            "All amounts are in Indian Rupees (₹)."
        )
