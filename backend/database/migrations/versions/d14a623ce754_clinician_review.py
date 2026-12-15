"""Append-only independent measurement review."""
from alembic import op
import sqlalchemy as sa
revision='d14a623ce754'
down_revision='c03f512bd643'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('examination_reviews',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('image_id',sa.String(36),sa.ForeignKey('examination_images.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('reviewed_by',sa.String(36),sa.ForeignKey('users.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('reviewer_name',sa.String(100),nullable=False),
        sa.Column('review_status',sa.String(30),nullable=False),
        sa.Column('ai_hc_mm',sa.Float),sa.Column('clinician_hc_mm',sa.Float),
        sa.Column('notes',sa.Text,nullable=False),sa.Column('created_at',sa.Integer,nullable=False),
        sa.Column('image_revision',sa.Integer,nullable=False),
        sa.CheckConstraint("review_status IN ('confirmed','corrected','rejected')"),
        sa.CheckConstraint("(review_status='rejected' AND clinician_hc_mm IS NULL) OR (review_status IN ('confirmed','corrected') AND clinician_hc_mm IS NOT NULL AND clinician_hc_mm > 0)"))
    op.create_index('ix_examination_reviews_image','examination_reviews',['image_id','created_at'])

def downgrade():
    raise RuntimeError('Restore a verified backup rather than deleting reviews.')
