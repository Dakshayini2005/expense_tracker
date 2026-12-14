"""Streamlit entry point.  Run from the project root:  streamlit run frontend/app.py"""

import streamlit as st

from api_client import ApiError
from components.forms import login_form, register_form
from components.sidebar import render_sidebar
from pages import add_transaction, analytics, budgets, dashboard, reports, settings, transactions
from session import flash, init_session, is_logged_in, log_in, show_flash

st.set_page_config(page_title="Expense Tracker", page_icon="💰", layout="wide")
init_session()


def render_auth_screen() -> None:
    """Login / registration screen shown to visitors who are not signed in."""
    _, centre, _ = st.columns([1, 2, 1])
    with centre:
        st.title("💰 Expense Tracker")
        st.caption("Track income and expenses, set budgets and understand your spending.")
        show_flash()
        login_tab, register_tab = st.tabs(["Log in", "Create account"])

        with login_tab:
            credentials = login_form()
            if credentials:
                try:
                    log_in(*credentials)
                except ApiError as error:
                    st.error(error.message)
                else:
                    st.rerun()

        with register_tab:
            details = register_form()
            if details:
                from api_client import ApiClient

                try:
                    ApiClient().register(*details)
                except ApiError as error:
                    st.error(error.message)
                else:
                    flash("Account created. Please log in.")
                    st.rerun()


if not is_logged_in():
    render_auth_screen()
else:
    navigation = st.navigation(
        [
            st.Page(
                dashboard.render, title="Dashboard", icon="📊", url_path="dashboard", default=True
            ),
            st.Page(transactions.render, title="Transactions", icon="🧾", url_path="transactions"),
            st.Page(
                add_transaction.render,
                title="Add Transaction",
                icon="➕",
                url_path="add-transaction",
            ),
            st.Page(budgets.render, title="Budgets", icon="🎯", url_path="budgets"),
            st.Page(analytics.render, title="Analytics", icon="📈", url_path="analytics"),
            st.Page(reports.render, title="Reports", icon="📄", url_path="reports"),
            st.Page(settings.render, title="Settings", icon="⚙️", url_path="settings"),
        ]
    )
    render_sidebar()
    navigation.run()
