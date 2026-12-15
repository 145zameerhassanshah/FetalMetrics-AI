"""One-time account recovery credentials."""
from alembic import op
import sqlalchemy as sa
revision = 'f36c845ea976'
down_revision = 'e25b734df865'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('password_recovery_tokens',
        sa.Column('token_hash',sa.String(64),primary_key=True),
        sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),
        sa.Column('password_fingerprint',sa.String(64),nullable=False),
        sa.Column('expires_at',sa.Integer(),nullable=False))
    op.create_index('ix_recovery_user','password_recovery_tokens',['user_id'])

def downgrade():
    op.drop_table('password_recovery_tokens')
