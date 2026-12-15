from datetime import datetime, timezone
from threading import Lock

import jwt
from fastapi import HTTPException, Response
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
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

# Implemeted lock to prevent multiple simultaneous refreshes of the same session, which could lead to race conditions and inconsistent session states.
session_lock = Lock()


# Saves the provided rows to the database
def save(*rows) -> None:
    #creates a db session and expires_on_commit=False prevents saved obj from being cleared after commit
    with Session(engine, expire_on_commit=False) as db:
        #puts all obj as ready to be saved in the db session
        db.add_all(rows)
        try:
            # sends the pending sql to mysql does not commit to verify the failures to be committed
            db.flush()
            db.commit()
            for row in rows:
                # Reloads each row
                db.refresh(row)
        except IntegrityError:
            db.rollback()
            raise
        except SQLAlchemyError:
            db.rollback()
            raise HTTPException(500, "Could not save session")


# Creates a new refresh token session
def new_session(user_id: int, session_start: datetime, family_id: str | None = None) -> SessionRow:
    session_id = new_id()#random 32-character string
    return SessionRow(
        id=session_id,#becomes the db session id
        family_id=family_id or session_id,#If no family_id is provided, the session ID itself becomes the family ID
        user_id=user_id,
        expiry=refresh_expiry(session_start),
    )


# Generates access and refresh tokens for the user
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
    # Returns the access token and user details
    return AuthResponse(
        access_token=create_access_token(user.id, session.id, session.expiry),
        user=User(id=user.id, username=user.username, role=user.role),
    )


# Registers a new client account
def register_user(register_data: RegisterRequest) -> User:
    user = UserRow(
        username=register_data.username.strip().lower(),
        password_hash=password_hash.hash(register_data.password),
        role="client",
    )
    # Handles duplicate usernames
    try:
        save(user)
    except IntegrityError:
        raise HTTPException(409, "Username already taken")
    return User(id=user.id, username=user.username, role=user.role)


# Verifies credentials and starts a new session
def login_user(username: str, password: str, response: Response) -> AuthResponse:
    with Session(engine) as db:
        query = select(UserRow).where(UserRow.username == username.strip().lower())
        user = db.exec(query).first()
    if user is None or not password_hash.verify(password, user.password_hash):
        raise HTTPException(401, "Wrong username or password")
    # Removes expired sessions before creating a new one
    delete_expired_sessions(user.id)
    session_start = datetime.now(timezone.utc)
    #Initially the same id's 
    session = new_session(user.id, session_start)
    save(session)
    return issue_tokens(user, session, session_start, response)


# Validates and rotates the refresh token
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
        # Ends the session if the token is invalid or already logged out
        if latest is None:
            delete_session_family(family_id)
            raise HTTPException(401, "Session expired")

        with Session(engine) as db:
            user = db.get(UserRow, int(payload["sub"]))
        # Ends the session if the user no longer exists
        if user is None:
            delete_session_family(family_id)
            raise HTTPException(401, "Session expired")
        session_start = datetime.fromtimestamp(payload["start"], timezone.utc)

        # Rotates the token if it is the latest one
        if latest.id == session_id:
            replacement = new_session(user.id, session_start, family_id)
            latest.replaced_at = datetime.now(timezone.utc)
            latest.replaced_by = replacement.id
            save(replacement, latest)
            latest = replacement

        # Removes expired sessions and issues new tokens
        delete_expired_sessions(user.id)
        return issue_tokens(user, latest, session_start, response)


# Ends the user's session and clears the refresh cookie
def logout_user(refresh_token: str | None, response: Response) -> None:
    if refresh_token is not None:
        try:
            payload = decode_token(refresh_token, REFRESH_SECRET, "refresh")
            # Deletes the entire refresh token family
            with session_lock:
                delete_session_family(payload["family"])
        except (jwt.PyJWTError, KeyError, ValueError):
            pass
    response.delete_cookie("refresh_token", path="/auth")