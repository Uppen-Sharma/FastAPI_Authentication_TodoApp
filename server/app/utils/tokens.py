import uuid
from datetime import datetime, timedelta, timezone

import jwt

from app.config import (
    ACCESS_MINUTES,
    ACCESS_SECRET,
    ALGORITHM,
    REFRESH_DAYS,
    REFRESH_SECRET,
    SESSION_MAX_DAYS,
)


# Token keys are standard JWT names, keep them as they are
# sub = user ID, sid = session ID, jti = JWT ID, exp = expiry


# Access token, never past the session expiry
def create_access_token(user_id: int, session_id: str, session_expiry: datetime) -> str:
    expiry = min(
        datetime.now(timezone.utc) + timedelta(minutes=ACCESS_MINUTES),
        session_expiry,
    )
    return jwt.encode(
        {"sub": str(user_id), "sid": session_id, "type": "access", "exp": expiry},
        ACCESS_SECRET,
        algorithm=ALGORITHM,
    )


# New session ID
def new_id() -> str:
    return uuid.uuid4().hex


# Refresh expiry, never past the max session length
def refresh_expiry(session_start: datetime) -> datetime:
    return min(
        datetime.now(timezone.utc) + timedelta(days=REFRESH_DAYS),
        session_start + timedelta(days=SESSION_MAX_DAYS),
    )


# Refresh token, family is the same for all tokens of one login
def create_refresh_token(
    user_id: int, jwt_id: str, family_id: str, session_start: datetime, expiry: datetime
) -> str:
    return jwt.encode(
        {
            "sub": str(user_id),
            "jti": jwt_id,
            "family": family_id,
            "type": "refresh",
            "start": int(session_start.timestamp()),
            "exp": expiry,
        },
        REFRESH_SECRET,
        algorithm=ALGORITHM,
    )


# Verify token and type
def decode_token(token: str, secret: str, token_type: str) -> dict:
    payload = jwt.decode(token, secret, algorithms=[ALGORITHM])
    if payload["type"] != token_type:
        raise ValueError
    return payload
