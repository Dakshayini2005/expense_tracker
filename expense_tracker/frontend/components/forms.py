"""Reusable forms. Each returns the validated payload on submit, or None."""

from datetime import date, datetime

import streamlit as st

PAYMENT_METHODS = ["cash", "upi", "card", "net_banking", "other"]


def _method_label(method: str) -> str:
    return method.replace("_", " ").title()


def login_form() -> tuple[str, str] | None:
    """Username/password form. Returns (username, password) on submit."""
    with st.form("login_form"):
        username = st.text_input("Username or email")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", type="primary", width="stretch")
    if not submitted:
        return None
    if not username.strip() or not password:
        st.error("Enter your username and password.")
        return None
    return username.strip(), password


def register_form() -> tuple[str, str, str] | None:
    """Sign-up form. Returns (username, email, password) on submit."""
    with st.form("register_form"):
        username = st.text_input("Username", help="3-50 letters, digits, '.', '_' or '-'")
        email = st.text_input("Email")
        password = st.text_input(
            "Password", type="password", help="At least 8 characters, with a letter and a digit"
        )
        confirm = st.text_input("Confirm password", type="password")
        submitted = st.form_submit_button("Create account", type="primary", width="stretch")
    if not submitted:
        return None
    if password != confirm:
        st.error("Passwords do not match.")
        return None
    if not username.strip() or not email.strip() or not password:
        st.error("Please fill in every field.")
        return None
    return username.strip(), email.strip(), password


def transaction_form(
    categories: list[dict],
    *,
    key: str,
    defaults: dict | None = None,
    submit_label: str = "Save transaction",
) -> dict | None:
    """Add/edit form. Pass ``defaults`` (an API transaction) to pre-fill it for editing."""
    is_edit = defaults is not None
    defaults = defaults or {}

    types = ["expense", "income"]
    chosen_type = st.radio(
        "Type",
        types,
        index=types.index(defaults.get("transaction_type", "expense")),
        horizontal=True,
        format_func=str.title,
        key=f"{key}_type",
    )
    options = [category for category in categories if category["type"] == chosen_type]
    if not options:
        st.warning(f"You have no {chosen_type} categories yet. Add one in Settings.")
        return None
    names = {category["id"]: category["name"] for category in options}
    ids = list(names)

    default_date = date.today()
    if defaults.get("transaction_date"):
        default_date = datetime.strptime(defaults["transaction_date"], "%Y-%m-%d").date()

    with st.form(key, clear_on_submit=not is_edit):
        category_id = st.selectbox(
            "Category",
            ids,
            index=ids.index(defaults["category_id"]) if defaults.get("category_id") in ids else 0,
            format_func=lambda item: names[item],
        )
        amount = st.number_input(
            "Amount (₹)",
            min_value=0.0,
            max_value=999_999_999.0,
            value=float(defaults.get("amount", 0) or 0),
            step=50.0,
            format="%.2f",
        )
        description = st.text_input(
            "Description", value=defaults.get("description", ""), max_chars=255
        )
        transaction_date = st.date_input("Date", value=default_date, max_value=date.today())
        current_method = defaults.get("payment_method", "upi")
        method = st.selectbox(
            "Payment method",
            PAYMENT_METHODS,
            index=PAYMENT_METHODS.index(current_method),
            format_func=_method_label,
        )
        submitted = st.form_submit_button(submit_label, type="primary")

    if not submitted:
        return None
    if amount <= 0:
        st.error("Amount must be greater than zero.")
        return None
    if not description.strip():
        st.error("Please add a short description.")
        return None
    return {
        "amount": f"{amount:.2f}",
        "category_id": category_id,
        "transaction_type": chosen_type,
        "description": description.strip(),
        "transaction_date": transaction_date.isoformat(),
        "payment_method": method,
    }


def category_form(*, key: str = "category_form") -> dict | None:
    """Form for creating a custom category."""
    with st.form(key, clear_on_submit=True):
        name = st.text_input("Name", max_chars=100)
        category_type = st.radio(
            "Type", ["expense", "income"], horizontal=True, format_func=str.title
        )
        description = st.text_input("Description (optional)", max_chars=255)
        submitted = st.form_submit_button("Add category", type="primary")
    if not submitted:
        return None
    if not name.strip():
        st.error("Please enter a category name.")
        return None
    return {"name": name.strip(), "type": category_type, "description": description.strip() or None}
