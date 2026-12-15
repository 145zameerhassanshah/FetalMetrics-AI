"""Add pregnancy dating information.

Revision ID: b92e401ac532
Revises: a81f290bc421
"""

from alembic import op
import sqlalchemy as sa


revision = "b92e401ac532"
down_revision = "a81f290bc421"
branch_labels = None
depends_on = None


def upgrade():

    op.add_column(
        "pregnancies",
        sa.Column(
            "dating_method",
            sa.String(30),
            nullable=False,
            server_default="unknown",
        ),
    )

    op.add_column(
        "pregnancies",
        sa.Column(
            "dating_confirmed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )

    op.add_column(
        "pregnancies",
        sa.Column(
            "dating_confirmed_by",
            sa.String(36),
            nullable=True,
        ),
    )

    op.add_column(
        "pregnancies",
        sa.Column(
            "dating_confirmed_at",
            sa.Integer(),
            nullable=True,
        ),
    )


def downgrade():

    raise RuntimeError(
        "Rollback requires a reviewed database "
        "migration to preserve pregnancy dating records."
    )