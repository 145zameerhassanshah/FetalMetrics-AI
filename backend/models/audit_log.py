
import time
import uuid

from sqlalchemy import (
    String,
    Integer,
    ForeignKey,
    Index,
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base


class AuditLog(Base):

    __tablename__ = "audit_logs"

    __table_args__ = (
        Index(
            "ix_audit_org_created",
            "organization_id",
            "created_at",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "organizations.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )

    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    resource_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    resource_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    created_at: Mapped[int] = mapped_column(
        Integer,
        default=lambda: int(time.time()),
        nullable=False,
    )
