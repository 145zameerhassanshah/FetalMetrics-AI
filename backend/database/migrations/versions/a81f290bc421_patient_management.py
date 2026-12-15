"""
Add patient management foundation.

Revision ID: a81f290bc421
Revises: 5751c32f3d8c
"""

from alembic import op
import sqlalchemy as sa


# Migration identifiers
revision = "a81f290bc421"
down_revision = "5751c32f3d8c"
branch_labels = None
depends_on = None


def upgrade():

    # =====================================================
    # Verify existing database foundation
    # =====================================================

    connection = op.get_bind()
    inspector = sa.inspect(connection)

    existing_tables = set(inspector.get_table_names())

    # Older installations already have these tables. Fresh installations do not.
    op.execute("""CREATE TABLE IF NOT EXISTS studies (id TEXT PRIMARY KEY, study_code TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','archived')))""")
    op.execute("""CREATE TABLE IF NOT EXISTS study_analyses (id TEXT PRIMARY KEY, study_id TEXT NOT NULL REFERENCES studies(id), created_at TEXT NOT NULL, image_path TEXT NOT NULL, overlay_path TEXT, model_code TEXT NOT NULL, result_status TEXT NOT NULL, hc_mm REAL, pixel_size_mm REAL NOT NULL, image_width INTEGER, image_height INTEGER, result_json TEXT NOT NULL)""")
    op.execute("CREATE INDEX IF NOT EXISTS idx_study_analyses_study ON study_analyses(study_id)")
    existing_tables = set(sa.inspect(connection).get_table_names())
    required_tables = {
        "organizations",
        "users",
        "studies",
        "study_analyses",
        "audit_logs",
    }

    missing_tables = required_tables - existing_tables

    if missing_tables:
        raise RuntimeError(
            "Required database tables are missing: "
            + ", ".join(sorted(missing_tables))
        )

    new_tables = {
        "patients",
        "pregnancies",
        "fetuses",
        "examination_links",
    }

    conflicting_tables = new_tables & existing_tables

    if conflicting_tables:
        raise RuntimeError(
            "Patient management tables already exist: "
            + ", ".join(sorted(conflicting_tables))
        )

    # =====================================================
    # Patients
    # =====================================================

    op.create_table(
        "patients",

        sa.Column(
            "id",
            sa.String(36),
            primary_key=True,
        ),

        sa.Column(
            "organization_id",
            sa.String(36),
            sa.ForeignKey(
                "organizations.id",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),

        sa.Column(
            "patient_code",
            sa.String(40),
            nullable=False,
        ),

        sa.Column(
            "full_name",
            sa.String(150),
            nullable=False,
        ),

        sa.Column(
            "date_of_birth",
            sa.Date(),
            nullable=True,
        ),

        sa.Column(
            "phone",
            sa.String(30),
            nullable=True,
        ),

        sa.Column(
            "email",
            sa.String(254),
            nullable=True,
        ),

        sa.Column(
            "address",
            sa.String(500),
            nullable=True,
        ),

        sa.Column(
            "notes",
            sa.Text(),
            nullable=True,
        ),

        sa.Column(
            "status",
            sa.String(20),
            nullable=False,
            server_default="active",
        ),

        sa.Column(
            "created_by",
            sa.String(36),
            sa.ForeignKey(
                "users.id",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),

        sa.Column(
            "created_at",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "updated_at",
            sa.Integer(),
            nullable=False,
        ),

        sa.UniqueConstraint(
            "organization_id",
            "patient_code",
            name="uq_patient_org_code",
        ),

        sa.CheckConstraint(
            "status IN ('active', 'archived')",
            name="ck_patient_status",
        ),

        sa.CheckConstraint(
            "length(trim(full_name)) >= 2",
            name="ck_patient_name",
        ),
    )

    op.create_index(
        "ix_patients_org_name",
        "patients",
        ["organization_id", "full_name"],
    )

    op.create_index(
        "ix_patients_org_status",
        "patients",
        ["organization_id", "status"],
    )

    op.create_index(
        "ix_patients_org_phone",
        "patients",
        ["organization_id", "phone"],
    )

    # =====================================================
    # Pregnancy records
    # =====================================================

    op.create_table(
        "pregnancies",

        sa.Column(
            "id",
            sa.String(36),
            primary_key=True,
        ),

        sa.Column(
            "patient_id",
            sa.String(36),
            sa.ForeignKey(
                "patients.id",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),

        sa.Column(
            "pregnancy_number",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "lmp_date",
            sa.Date(),
            nullable=True,
        ),

        sa.Column(
            "estimated_due_date",
            sa.Date(),
            nullable=True,
        ),

        sa.Column(
            "status",
            sa.String(20),
            nullable=False,
            server_default="active",
        ),

        sa.Column(
            "notes",
            sa.Text(),
            nullable=True,
        ),

        sa.Column(
            "created_at",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "updated_at",
            sa.Integer(),
            nullable=False,
        ),

        sa.UniqueConstraint(
            "patient_id",
            "pregnancy_number",
            name="uq_patient_pregnancy_number",
        ),

        sa.CheckConstraint(
            "pregnancy_number > 0",
            name="ck_pregnancy_number",
        ),

        sa.CheckConstraint(
            "status IN ('active', 'closed', 'archived')",
            name="ck_pregnancy_status",
        ),

        sa.CheckConstraint(
            "estimated_due_date IS NULL "
            "OR lmp_date IS NULL "
            "OR estimated_due_date > lmp_date",
            name="ck_pregnancy_dates",
        ),
    )

    op.create_index(
        "ix_pregnancies_patient_status",
        "pregnancies",
        ["patient_id", "status"],
    )

    # =====================================================
    # Fetus identification
    # Supports single and multiple pregnancies
    # =====================================================

    op.create_table(
        "fetuses",

        sa.Column(
            "id",
            sa.String(36),
            primary_key=True,
        ),

        sa.Column(
            "pregnancy_id",
            sa.String(36),
            sa.ForeignKey(
                "pregnancies.id",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),

        sa.Column(
            "fetus_number",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "label",
            sa.String(40),
            nullable=False,
        ),

        sa.Column(
            "created_at",
            sa.Integer(),
            nullable=False,
        ),

        sa.UniqueConstraint(
            "pregnancy_id",
            "fetus_number",
            name="uq_pregnancy_fetus",
        ),

        sa.CheckConstraint(
            "fetus_number > 0",
            name="ck_fetus_number",
        ),
    )

    # =====================================================
    # Examination links
    # Connect existing ultrasound studies to patients
    # without replacing existing study tables
    # =====================================================

    op.create_table(
        "examination_links",

        sa.Column(
            "study_id",
            sa.String(36),
            sa.ForeignKey(
                "studies.id",
                ondelete="RESTRICT",
            ),
            primary_key=True,
        ),

        sa.Column(
            "fetus_id",
            sa.String(36),
            sa.ForeignKey(
                "fetuses.id",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),

        sa.Column(
            "examination_date",
            sa.Date(),
            nullable=False,
        ),

        sa.Column(
            "laboratory_name",
            sa.String(150),
            nullable=True,
        ),

        sa.Column(
            "created_by",
            sa.String(36),
            sa.ForeignKey(
                "users.id",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),

        sa.Column(
            "created_at",
            sa.Integer(),
            nullable=False,
        ),
    )

    op.create_index(
        "ix_examination_fetus",
        "examination_links",
        ["fetus_id", "examination_date"],
    )

    print(
        "Patient management foundation created successfully."
    )


def downgrade():

    # Prevent accidental loss of patient information.

    connection = op.get_bind()

    tables = [
        "examination_links",
        "fetuses",
        "pregnancies",
        "patients",
    ]

    for table in tables:

        count = connection.execute(
            sa.text(f"SELECT COUNT(*) FROM {table}")
        ).scalar_one()

        if count > 0:
            raise RuntimeError(
                f"Downgrade blocked: {table} contains records. "
                "Export and preserve medical records before rollback."
            )

    # Remove tables in reverse dependency order.

    op.drop_index(
        "ix_examination_fetus",
        table_name="examination_links",
    )

    op.drop_table("examination_links")

    op.drop_table("fetuses")

    op.drop_index(
        "ix_pregnancies_patient_status",
        table_name="pregnancies",
    )

    op.drop_table("pregnancies")

    op.drop_index(
        "ix_patients_org_phone",
        table_name="patients",
    )

    op.drop_index(
        "ix_patients_org_status",
        table_name="patients",
    )

    op.drop_index(
        "ix_patients_org_name",
        table_name="patients",
    )

    op.drop_table("patients")
