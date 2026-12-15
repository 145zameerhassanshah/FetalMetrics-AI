"""Immutable experimental report versions."""
from alembic import op
import sqlalchemy as sa
revision='e25b734df865'
down_revision='d14a623ce754'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('examination_reports',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('study_id',sa.String(36),sa.ForeignKey('examination_links.study_id',ondelete='RESTRICT'),nullable=False),
        sa.Column('version',sa.Integer(),nullable=False),
        sa.Column('created_by',sa.String(36),sa.ForeignKey('users.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('created_at',sa.Integer(),nullable=False),
        sa.Column('snapshot_json',sa.Text(),nullable=False),
        sa.UniqueConstraint('study_id','version'),sa.CheckConstraint('version > 0'))

def downgrade():
    raise RuntimeError('Restore a verified backup instead of deleting report history.')
