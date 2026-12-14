"""Sidebar: signed-in user and logout button."""

import streamlit as st

from session import log_out


def render_sidebar() -> None:
    """Show who is logged in and a Logout button below the page navigation."""
    user = st.session_state.get("user") or {}
    with st.sidebar:
        st.divider()
        st.caption(f"Signed in as **{user.get('username', '')}**")
        if st.button("Logout", icon="🚪", key="logout_button", width="stretch"):
            log_out()
            st.rerun()
