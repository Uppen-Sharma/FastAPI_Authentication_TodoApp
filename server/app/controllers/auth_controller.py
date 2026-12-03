from datetime import datetime, timezone
from threading import Lock

import jwt
from fastapi import HTTPException, Response
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.config import COOKIE_SECURE, REFRESH_SECRET
from app.models import AuthResponse, RegisterRequest, User
from app.utils.mysql import SessionRow, UserRow, engine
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
session_lock = Lock()


# Save rows together, all or nothing
def save(*rows) -> None:
    with Session(engine, expire_on_commit=False) as db:
        db.add_all(rows)
        db.commit()


# New session, family_id is empty on login
def new_session(user_id: int, session_start: datetime, family_id: str | None = None) -> SessionRow:
    session_id = new_id()
    return SessionRow(
        id=session_id,
        family_id=family_id or session_id,
        user_id=user_id,
        expiry=refresh_expiry(session_start),
    )


# Issue both tokens for a session
def issue_tokens(user: UserRow, session: SessionRow, session_start: datetime, response: Response) -> AuthResponse:
    new_refresh_token = create_refresh_token(
        user.id, session.id, session.family_id, session_start, session.expiry
    )
    response.set_cookie(
        "refresh_token",
        new_refresh_token,
        max_age=int((session.expiry - datetime.now(timezone.utc)).total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/auth",
    )
    # Return access token and user
    return AuthResponse(
        access_token=create_access_token(user.id, session.id, session.expiry),
        user=User(id=user.id, username=user.username, role=user.role),
    )


# Register new user
def register_user(register_data: RegisterRequest) -> User:
    user = UserRow(
        username=register_data.username.strip().lower(),
        password_hash=password_hash.hash(register_data.password),
        role="client",
    )
    # The database allows each username only once
    try:
        save(user)
    except IntegrityError:
        raise HTTPException(409, "Username already taken")
    return User(id=user.id, username=user.username, role=user.role)


# Login user
def login_user(username: str, password: str, response: Response) -> AuthResponse:
    with Session(engine) as db:
        query = select(UserRow).where(UserRow.username == username.strip().lower())
        user = db.exec(query).first()
    if user is None or not password_hash.verify(password, user.password_hash):
        raise HTTPException(401, "Wrong username or password")
    # Delete old sessions, then create a new one (id = family_id) and issue tokens
    delete_expired_sessions(user.id)
    session_start = datetime.now(timezone.utc)
    session = new_session(user.id, session_start)
    save(session)
    return issue_tokens(user, session, session_start, response)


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

        with Session(engine) as db:
            user = db.get(UserRow, int(payload["sub"]))
        # User no longer exists delete the family and force login
        if user is None:
            delete_session_family(family_id)
            raise HTTPException(401, "Session expired")
        session_start = datetime.fromtimestamp(payload["start"], timezone.utc)

        # is the latest session the cookies own if yes first use do this else repeat within grace period, if not then the cookie is old and reused after grace, so delete the family and force login
        if latest.id == session_id:
            replacement = new_session(user.id, session_start, family_id)
            latest.replaced_at = datetime.now(timezone.utc)
            latest.replaced_by = replacement.id
            save(replacement, latest)
            latest = replacement

        delete_expired_sessions(user.id)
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