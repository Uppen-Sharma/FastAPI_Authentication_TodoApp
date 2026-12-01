from datetime import datetime, timezone
from threading import Lock

import jwt
from fastapi import HTTPException, Response

from app.config import COOKIE_SECURE, REFRESH_SECRET
from app.models import AuthResponse, RegisterRequest, User
from app.utils.db import database
from app.utils.password import password_hash
from app.utils.sessions import (
    delete_expired_sessions,
    delete_session_family,
    get_latest_session,
)
from app.utils.tokens import (
    create_access_token,
    create_refresh_token,
    decode_token,
    new_id,
    refresh_expiry,
)

# One at a time, works with a single API process
register_lock = Lock()
session_lock = Lock()


# Save a new session, family_id is empty on login
def create_session(user_id: int, session_start: datetime, family_id: str | None = None) -> dict:
    session_id = new_id()
    session = {
        "id": session_id,
        "family_id": family_id or session_id,
        "user_id": user_id,
        "expiry": refresh_expiry(session_start).isoformat(),
    }
    database.post("/refresh_tokens", json=session)
    return session


# Issue both tokens for a session
def issue_tokens(user: dict, session: dict, session_start: datetime, response: Response) -> AuthResponse:
    expiry = datetime.fromisoformat(session["expiry"])
    new_refresh_token = create_refresh_token(
        user["id"], session["id"], session["family_id"], session_start, expiry
    )
    response.set_cookie(
        "refresh_token",
        new_refresh_token,
        max_age=int((expiry - datetime.now(timezone.utc)).total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/auth",
    )
    # Return access token and user
    return AuthResponse(
        access_token=create_access_token(user["id"], session["id"], expiry),
        user=User(id=user["id"], username=user["username"], role=user.get("role", "client")),
    )


# Register new user
def register_user(register_data: RegisterRequest) -> User:
    username = register_data.username.strip().lower()
    hashed_password = password_hash.hash(register_data.password)
    # Check and save together, so a name is saved only once
    with register_lock:
        if database.get("/users", params={"username": username}).json():
            raise HTTPException(409, "Username already taken")
        user = database.post(
            "/users",
            json={"username": username, "password_hash": hashed_password, "role": "client"},
        ).json()
    return User(id=user["id"], username=user["username"], role=user["role"])


# Login user
def login_user(username: str, password: str, response: Response) -> AuthResponse:
    users = database.get("/users", params={"username": username.strip().lower()}).json()
    if not users or not password_hash.verify(password, users[0]["password_hash"]):
        raise HTTPException(401, "Wrong username or password")
    # Delete old sessions, then create a new one (id = family_id) and issue tokens
    delete_expired_sessions(users[0]["id"])
    session_start = datetime.now(timezone.utc)
    session = create_session(users[0]["id"], session_start)
    return issue_tokens(users[0], session, session_start, response)


# Refresh tokens
def refresh_session(refresh_token: str | None, response: Response) -> AuthResponse | None:
    if refresh_token is None:
        return None
    try:
        payload = decode_token(refresh_token, REFRESH_SECRET, "refresh")
        session_id, family_id = payload["jti"], payload["family"]
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(401, "Session expired")

    with session_lock:
        latest = get_latest_session(session_id)
        # Old cookie reused after grace, or already logged out are both deleted, so delete the family and force login
        if latest is None:
            delete_session_family(family_id)
            raise HTTPException(401, "Session expired")

        db_response = database.get(f"/users/{payload['sub']}")
        # User no longer exists delete the family and force login
        if db_response.status_code != 200:
            delete_session_family(family_id)
            raise HTTPException(401, "Session expired")
        user = db_response.json()
        session_start = datetime.fromtimestamp(payload["start"], timezone.utc)

        # is the latest session the cookies own if yes first use do this else repeat within grace period, if not then the cookie is old and reused after grace, so delete the family and force login
        if latest["id"] == session_id:
            latest = create_session(user["id"], session_start, family_id)
            database.patch(
                f"/refresh_tokens/{session_id}",
                json={
                    "replaced_at": datetime.now(timezone.utc).isoformat(),
                    "replaced_by": latest["id"],
                },
            )

        delete_expired_sessions(user["id"])
        return issue_tokens(user, latest, session_start, response)


# Logout
def logout_user(refresh_token: str | None, response: Response) -> None:
    if refresh_token is not None:
        try:
            payload = decode_token(refresh_token, REFRESH_SECRET, "refresh")
            # if valid token then delete the family session that was created if not then just delete the cookie from the client
            with session_lock:
                delete_session_family(payload["family"])
        except (jwt.PyJWTError, KeyError, ValueError):
            pass
    response.delete_cookie("refresh_token", path="/auth")
