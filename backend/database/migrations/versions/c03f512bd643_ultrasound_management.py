"""Patient-linked ultrasound images."""
from alembic import op
import sqlalchemy as sa
revision = 'c03f512bd643'
down_revision = 'b92e401ac532'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('examination_images',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('study_id', sa.String(36), sa.ForeignKey('examination_links.study_id', ondelete='RESTRICT'), nullable=False),
        sa.Column('original_filename', sa.String(255), nullable=False),
        sa.Column('storage_key', sa.String(500), nullable=False, unique=True),
        sa.Column('overlay_key', sa.String(500)),
        sa.Column('mime_type', sa.String(50), nullable=False),
        sa.Column('file_size', sa.Integer, nullable=False),
        sa.Column('image_width', sa.Integer, nullable=False),
        sa.Column('image_height', sa.Integer, nullable=False),
        sa.Column('sha256', sa.String(64), nullable=False),
        sa.Column('analysis_status', sa.String(30), nullable=False, server_default='pending'),
        sa.Column('calibration_source', sa.String(50)),
        sa.Column('pixel_size_mm', sa.Float), sa.Column('hc_mm', sa.Float),
        sa.Column('model_code', sa.String(40)), sa.Column('result_json', sa.Text),
        sa.Column('analysis_message', sa.Text),
        sa.Column('created_by', sa.String(36), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('created_at', sa.Integer, nullable=False), sa.Column('updated_at', sa.Integer, nullable=False),
        sa.UniqueConstraint('study_id','sha256',name='uq_examination_image_hash'),
        sa.CheckConstraint("analysis_status IN ('pending','processing','completed','scale_unavailable','failed')",name='ck_examination_analysis_status'),
        sa.CheckConstraint("hc_mm IS NULL OR (hc_mm > 0 AND pixel_size_mm IS NOT NULL AND pixel_size_mm > 0 AND calibration_source IS NOT NULL AND analysis_status='completed')",name='ck_examination_measurement'),
        sa.CheckConstraint('file_size > 0 AND image_width > 0 AND image_height > 0',name='ck_examination_image_dimensions'))
    op.create_index('ix_examination_images_study','examination_images',['study_id'])

def downgrade():
    raise RuntimeError('Restore a verified backup rather than deleting ultrasound records.')
