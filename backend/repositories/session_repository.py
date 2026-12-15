from sqlalchemy import select, update
from sqlalchemy.orm import Session
from backend.models.session import UserSession
from backend.models.user import User
from backend.models.organization import Organization
from backend.config.security import security_config

def active_conditions(token_hash, now):
    return (UserSession.token_hash == token_hash, UserSession.revoked_at.is_(None),
            UserSession.expires_at > now, UserSession.last_seen > now-security_config.IDLE_SECONDS)

def create_session(db: Session, user_id: str, token_hash: str, now: int):
    db.add(UserSession(token_hash=token_hash, user_id=user_id, created_at=now,
        expires_at=now+security_config.SESSION_SECONDS, last_seen=now))

def find_active_session(db: Session, token_hash: str, now: int):
    stmt=select(UserSession, User, Organization).join(User, User.id==UserSession.user_id).join(
        Organization, Organization.id==User.organization_id).where(*active_conditions(token_hash,now),
        User.active.is_(True), Organization.active.is_(True))
    return db.execute(stmt).one_or_none()

def touch_session(db: Session, token_hash: str, now: int):
    return db.execute(update(UserSession).where(*active_conditions(token_hash,now)).values(last_seen=now)).rowcount == 1

def revoke_session(db: Session, token_hash: str, now: int):
    return db.execute(update(UserSession).where(UserSession.token_hash==token_hash,
        UserSession.revoked_at.is_(None)).values(revoked_at=now)).rowcount == 1
