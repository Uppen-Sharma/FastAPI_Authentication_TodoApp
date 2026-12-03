from datetime import datetime, timezone

import httpx

from app.config import REFRESH_GRACE_SECONDS
from app.utils.db import database


# Long time since session was replaced
# make sure that session was in grace but not for too long 
def is_stale(session: dict) -> bool:
    replaced_at = session.get("replaced_at")
    if replaced_at is None:
        return False
    age = datetime.now(timezone.utc) - datetime.fromisoformat(replaced_at)
    return age.total_seconds() > REFRESH_GRACE_SECONDS


# Check session is live
def get_live_session(session_id: str) -> dict | None:
    db_response = database.get(f"/refresh_tokens/{session_id}")
    if db_response.status_code != 200:
        return None
    session = db_response.json()
    return None if is_stale(session) else session


# Follow replacements to the newest session
def get_latest_session(session_id: str) -> dict | None:
    session = get_live_session(session_id)
    while session is not None and session.get("replaced_by"):
        session = get_live_session(session["replaced_by"])
    return session


# End every session of one login
def delete_session_family(family_id: str) -> None:
    sessions = database.get("/refresh_tokens", params={"family_id": family_id}).json()
    for session in sessions:
        database.delete(f"/refresh_tokens/{session['id']}")


# Remove dead sessions
def delete_expired_sessions(user_id: int) -> None:
    now = datetime.now(timezone.utc)
    try:
        sessions = database.get("/refresh_tokens", params={"user_id": user_id}).json()
        for session in sessions:
            expired = datetime.fromisoformat(session["expiry"]) < now
            if expired or is_stale(session):
                database.delete(f"/refresh_tokens/{session['id']}")
    except httpx.HTTPError:
        pass  # A failed cleanup is retried next time
