"""Custom access policies and personal activity read receipts."""
from alembic import op
import sqlalchemy as sa
revision='ab92f134c801'
down_revision='f36c845ea976'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('access_roles',sa.Column('id',sa.String(36),primary_key=True),sa.Column('organization_id',sa.String(36),sa.ForeignKey('organizations.id'),nullable=False),sa.Column('name',sa.String(80),nullable=False),sa.Column('permissions_json',sa.Text(),nullable=False),sa.UniqueConstraint('organization_id','name'))
    op.create_table('access_policy',sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id'),primary_key=True))
    op.create_table('access_assignments',sa.Column('user_id',sa.String(36),sa.ForeignKey('access_policy.user_id',ondelete='CASCADE'),primary_key=True),sa.Column('role_id',sa.String(36),sa.ForeignKey('access_roles.id',ondelete='CASCADE'),primary_key=True))
    op.create_table('activity_receipts',sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),primary_key=True),sa.Column('event_id',sa.String(36),sa.ForeignKey('audit_logs.id',ondelete='CASCADE'),primary_key=True))

def downgrade():
    for table in ('activity_receipts','access_assignments','access_policy','access_roles'):op.drop_table(table)
