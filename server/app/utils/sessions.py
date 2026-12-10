from datetime import datetime, timezone

from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, delete, select

from app.config import REFRESH_GRACE_SECONDS
from app.utils.mysql import SessionRow, engine


# Long time since session was replaced
def is_stale(session: SessionRow) -> bool:
    if session.replaced_at is None:
        return False
    age = datetime.now(timezone.utc) - session.replaced_at
    return age.total_seconds() > REFRESH_GRACE_SECONDS


# Check session is live
def get_live_session(session_id: str) -> SessionRow | None:
    with Session(engine) as db:
        session = db.get(SessionRow, session_id)
    if session is None or is_stale(session):
        return None
    return session


# Follow replacements to the newest session
def get_latest_session(session_id: str) -> SessionRow | None:
    session = get_live_session(session_id)
    while session is not None and session.replaced_by:
        session = get_live_session(session.replaced_by)
    return session


# End every session of one login
def delete_session_family(family_id: str) -> None:
    with Session(engine) as db:
        try:
            db.exec(delete(SessionRow).where(SessionRow.family_id == family_id))
            db.flush()
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            raise


# Remove dead sessions
def delete_expired_sessions(user_id: int) -> None:
    now = datetime.now(timezone.utc)
    with Session(engine) as db:
        try:
            query = select(SessionRow).where(SessionRow.user_id == user_id)
            for session in db.exec(query).all():
                if session.expiry < now or is_stale(session):
                    db.delete(session)
            db.flush()
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            raise