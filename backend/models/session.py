
import time

from sqlalchemy import (
    String,
    Integer,
    ForeignKey,
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base


class UserSession(Base):

    __tablename__ = "user_sessions"

    token_hash: Mapped[str] = mapped_column(
        String(64),
        primary_key=True,
    )

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    created_at: Mapped[int] = mapped_column(
        Integer,
        default=lambda: int(time.time()),
        nullable=False,
    )

    expires_at: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        index=True,
    )

    last_seen: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    revoked_at: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
