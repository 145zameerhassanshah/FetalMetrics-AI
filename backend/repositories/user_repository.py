from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.user import User
from backend.models.organization import Organization


def find_by_email(
    db: Session,
    email: str,
) -> User | None:

    statement = select(User).where(
        User.email == email.strip().lower()
    )

    return db.scalar(statement)


def find_active_account(
    db: Session,
    email: str,
):

    statement = (
        select(User, Organization)
        .join(
            Organization,
            User.organization_id == Organization.id,
        )
        .where(
            User.email == email.strip().lower(),
            User.active.is_(True),
            Organization.active.is_(True),
        )
    )

    return db.execute(statement).one_or_none()


def update_last_login(
    user: User,
    timestamp: int,
):

    user.last_login_at = timestamp