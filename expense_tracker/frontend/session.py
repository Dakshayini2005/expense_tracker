"""Streamlit session helpers: login state, flash messages and API error handling."""

from collections.abc import Callable
from functools import wraps
from typing import Any

import streamlit as st

from api_client import ApiClient, ApiError


def init_session() -> None:
    """Create the session keys the app relies on."""
    st.session_state.setdefault("token", None)
    st.session_state.setdefault("user", None)
    st.session_state.setdefault("flash", [])


def get_client() -> ApiClient:
    """An API client carrying the logged-in user's token."""
    return ApiClient(token=st.session_state.get("token"))


def is_logged_in() -> bool:
    return bool(st.session_state.get("token"))


def log_in(username: str, password: str) -> None:
    """Authenticate and remember the token and profile in the session."""
    client = ApiClient()
    token = client.login(username, password)
    st.session_state["token"] = token
    st.session_state["user"] = client.me()


def log_out() -> None:
    """Forget everything about the current user."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    init_session()


def flash(message: str, level: str = "success") -> None:
    """Queue a message that survives the next ``st.rerun()``."""
    st.session_state.setdefault("flash", []).append((level, message))


def show_flash() -> None:
    """Display and clear queued messages."""
    for level, message in st.session_state.get("flash", []):
        getattr(st, level, st.info)(message)
    st.session_state["flash"] = []


def show_api_error(error: ApiError) -> None:
    """Show an API error; an expired login sends the user back to the login screen."""
    if error.status_code == 401 and is_logged_in():
        log_out()
        flash("Your session expired. Please log in again.", "warning")
        st.rerun()
    st.error(error.message)


def guarded(render: Callable[[], Any]) -> Callable[[], Any]:
    """Decorator for page functions: turn ApiError into a friendly message."""

    @wraps(render)
    def wrapper() -> Any:
        try:
            return render()
        except ApiError as error:
            show_api_error(error)

    return wrapper
