# Simple password gate based on Streamlit secrets.
import hmac

import streamlit as st


def check_password() -> bool:
    """Return True if the user is authenticated, otherwise display the login form."""
    if st.session_state.get("authenticated", False):
        return True

    st.title("🌍 AI Expatriation Advisor")
    with st.form("login_form"):
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")

    if submitted:
        # Constant-time comparison (encode to bytes to support non-ASCII characters)
        if hmac.compare_digest(password.encode(), st.secrets["APP_PASSWORD"].encode()):
            st.session_state["authenticated"] = True
            st.rerun()  # Reload the page to display the app
        st.error("😕 Incorrect password")

    return False