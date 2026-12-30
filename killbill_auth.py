"""Server-side KillBill login. Only Sid and Vijay can enter the app.

Existing OneShot PBKDF2 verifiers are provisioned privately by the administrator.
No member codes, hashes, or database credentials belong in source control.
"""
from collections import deque
import hashlib
import hmac
import json
import re
from threading import Lock
import time

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx
from invoice_archive import ArchiveError, configured_client

ALLOWED_MEMBERS = frozenset(("Sid", "Vijay"))
TABLE = "killbill_member_verifiers"
AUTH_MEMBER = "_killbill_authenticated_member"
AUTH_UNTIL = "_killbill_authenticated_until"
MAX_SESSION_SECONDS = 8 * 3600
WINDOW_SECONDS = 900
ATTEMPT_LIMIT = 8


def valid_code(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9]{4,6}", value) is not None


def identify_member(code, verifiers):
    """Verify the same PBKDF2 algorithm as OneShot, never compare raw codes."""
    if not valid_code(code):
        return None
    if len(verifiers) != 2 or {row.get("member") for row in verifiers} != ALLOWED_MEMBERS:
        raise ArchiveError("Member login configuration unavailable.")
    matched = []
    for row in verifiers:
        try:
            salt = bytes.fromhex(row["salt_hex"])
            expected = bytes.fromhex(row["digest_hex"])
            if not 8 <= len(salt) <= 64 or len(expected) != 32:
                raise ValueError()
        except (TypeError, ValueError, KeyError):
            raise ArchiveError("Member login configuration unavailable.") from None
        candidate = hashlib.pbkdf2_hmac("sha256", code.encode(), salt, 600_000)
        if hmac.compare_digest(candidate, expected):
            matched.append(row["member"])
    # A collision or duplicate code must not authenticate the wrong employee.
    return matched[0] if len(matched) == 1 else None


def fetch_verifiers():
    client = configured_client()
    if not client:
        raise ArchiveError("Member login configuration unavailable.")
    try:
        rows = json.loads(client._request("GET", f"/rest/v1/{TABLE}?select=member,salt_hex,digest_hex&limit=3"))
        if not isinstance(rows, list):
            raise ValueError()
        return rows
    except (TypeError, ValueError, KeyError):
        raise ArchiveError("Member login configuration unavailable.") from None


@st.cache_resource
def _attempts():
    return Lock(), deque()


def permit_attempt():
    """Shared process throttle, not a bypassable per-widget counter."""
    lock, attempts = _attempts()
    now = time.monotonic()
    with lock:
        while attempts and now - attempts[0] > WINDOW_SECONDS:
            attempts.popleft()
        if len(attempts) >= ATTEMPT_LIMIT:
            return False
        attempts.append(now)
        return True


def is_authenticated():
    return (st.session_state.get(AUTH_MEMBER) in ALLOWED_MEMBERS
            and time.monotonic() < st.session_state.get(AUTH_UNTIL, 0))


def end_session():
    # Invalidate both auth and every draft/upload/history widget on logout.
    for key in list(st.session_state.keys()):
        del st.session_state[key]


def require_login():
    # Existing pure-function tests import app.py outside a running Streamlit
    # server. No browser/session exists in this non-serving context.
    if get_script_run_ctx(suppress_warning=True) is None:
        return None
    if is_authenticated():
        return st.session_state[AUTH_MEMBER]
    if AUTH_MEMBER in st.session_state:
        end_session()
    st.markdown("""
<style>
[data-testid="stAppViewContainer"]{background:radial-gradient(circle at 50% 18%,rgba(211,47,47,.14),transparent 28rem),#f5f5f7}
[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stAppViewerBadge"]{display:none!important}
[data-testid="stMainBlockContainer"],.block-container{max-width:520px;padding-top:15vh}
.login-heading{text-align:center;margin-bottom:24px}
.login-heading h1{margin:0;color:#D32F2F;font:800 2.5rem -apple-system,BlinkMacSystemFont,'SF Pro Display',sans-serif;letter-spacing:-.045em}
[data-testid="stForm"]{padding:24px;border:1px solid rgba(255,255,255,.9);border-radius:24px;background:rgba(255,255,255,.75);box-shadow:0 18px 50px rgba(31,52,78,.12);backdrop-filter:blur(24px);-webkit-backdrop-filter:blur(24px)}
[data-testid="InputInstructions"]{display:none!important}
[data-testid="stFormSubmitButton"] button{width:100%;min-height:44px;border:0;border-radius:999px;color:#fff;background:#D32F2F;font-weight:700}
</style>
<div class="login-heading"><h1>KillBill</h1></div>
""", unsafe_allow_html=True)
    with st.form("killbill_member_login", clear_on_submit=True):
        code = st.text_input("Enter the member access code to continue", type="password", max_chars=6)
        submitted = st.form_submit_button("Continue", use_container_width=True)
    if submitted:
        if not permit_attempt():
            st.error("Too many sign-in attempts. Please wait 15 minutes and try again.")
        elif not valid_code(code):
            st.error("Incorrect access code. Please try again.")
        else:
            try:
                member = identify_member(code, fetch_verifiers())
            except (ArchiveError, ValueError, KeyError, TypeError, OSError):
                st.error("Sign-in is temporarily unavailable. Please try again later.")
            else:
                if member:
                    # Remove the prior app state, including historical history
                    # privileges, before granting the new member session.
                    end_session()
                    st.session_state[AUTH_MEMBER] = member
                    st.session_state[AUTH_UNTIL] = time.monotonic() + MAX_SESSION_SECONDS
                    st.rerun()
                st.error("Incorrect access code. Please try again.")
    st.stop()
