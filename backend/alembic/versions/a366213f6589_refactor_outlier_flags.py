"""refactor_outlier_flags

Revision ID: a366213f6589
Revises: bcb63216c658
Create Date: 2026-06-23 11:06:42.958714
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a366213f6589'
down_revision: Union[str, None] = 'bcb63216c658'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop the existing outlier_flags table (empty, safe to drop)
    op.drop_table('outlier_flags')
    
    # Recreate the table with the new schema
    op.create_table(
        'outlier_flags',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('district_id', sa.Integer(), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('outlier_type', sa.String(length=50), nullable=False),
        sa.Column('severity', sa.String(length=20), nullable=False, server_default='moderate'),
        sa.Column('triggering_index', sa.String(length=50), nullable=False),
        sa.Column('index_value', sa.Float(), nullable=False),
        sa.Column('deviation_score', sa.Float(), nullable=False),
        sa.Column('confidence_score', sa.Float(), nullable=False),
        sa.Column('explanation', sa.Text(), nullable=True),
        sa.Column('methodology_version', sa.String(length=20), nullable=False, server_default='v1.0'),
        sa.Column('detected_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['district_id'], ['districts.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint(
            "outlier_type IN ('performance_positive', 'performance_negative', 'data_anomaly', 'structural_mismatch')",
            name="ck_outlier_type_valid"
        ),
        sa.CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical', 'moderate', 'severe')",
            name="ck_outlier_severity_valid"
        )
    )


def downgrade() -> None:
    # Drop the new outlier_flags table
    op.drop_table('outlier_flags')
    
    # Recreate the old outlier_flags table
    op.create_table(
        'outlier_flags',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('district_id', sa.Integer(), nullable=False),
        sa.Column('outlier_type', sa.String(length=50), nullable=False),
        sa.Column('severity', sa.String(length=20), nullable=False, server_default='medium'),
        sa.Column('metric_name', sa.String(length=100), nullable=True),
        sa.Column('infra_score', sa.Float(), nullable=True),
        sa.Column('outcome_value', sa.Float(), nullable=True),
        sa.Column('z_score', sa.Float(), nullable=True),
        sa.Column('explanation', sa.Text(), nullable=True),
        sa.Column('methodology_version', sa.String(length=20), nullable=False, server_default='v1.0'),
        sa.Column('detected_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['district_id'], ['districts.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint(
            "outlier_type IN ('good_infra_poor_outcome', 'poor_infra_good_outcome')",
            name="ck_outlier_type_valid"
        ),
        sa.CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_outlier_severity_valid"
        )
    )

