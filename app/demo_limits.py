"""Guards for a public deployment of the GitHub App (all opt-in via environment variables).

* ``ALLOWED_OWNERS``: comma-separated GitHub account/org logins. When set, webhooks for any other owner are ignored
  before anything is stored or any LLM call is made (anyone can install a public GitHub App; this keeps the bill
  bounded to repositories you chose).
* ``DAILY_PR_CAP``: global number of PR analyses per UTC day across all installations (0 / unset = unlimited).
"""
import os
import threading
from datetime import datetime, timezone

_lock = threading.Lock()
_state = {"day": "", "count": 0}


def allowed_owners() -> set:
    raw = os.getenv("ALLOWED_OWNERS", "")
    return {o.strip().lower() for o in raw.split(",") if o.strip()}


def owner_allowed(owner: str) -> bool:
    allow = allowed_owners()
    return not allow or (owner or "").lower() in allow


def take_daily_budget() -> bool:
    """Count one analysis; False once the global daily cap is reached."""
    try:
        cap = int(os.getenv("DAILY_PR_CAP", "0"))
    except ValueError:
        cap = 0
    if cap <= 0:
        return True
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _lock:
        if _state["day"] != today:
            _state.update(day=today, count=0)
        if _state["count"] >= cap:
            return False
        _state["count"] += 1
        return True


def reset_for_tests() -> None:
    with _lock:
        _state.update(day="", count=0)
