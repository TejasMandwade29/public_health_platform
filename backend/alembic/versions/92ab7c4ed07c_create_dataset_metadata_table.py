"""create_dataset_metadata_table

Revision ID: 92ab7c4ed07c
Revises: 3edd70c101cf
Create Date: 2026-06-23 07:01:28.711986
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '92ab7c4ed07c'
down_revision: Union[str, None] = '3edd70c101cf'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create dataset_metadata table
    op.create_table(
        'dataset_metadata',
        sa.Column('source', sa.String(length=50), nullable=False, comment="Data source identifier (e.g. 'hmis', 'nfhs5', 'rhs', 'census')"),
        sa.Column('year', sa.Integer(), nullable=False, comment='Base reporting year (e.g. 2023)'),
        sa.Column('reporting_period', sa.String(length=50), nullable=False, comment="Original string representing the fiscal year or reporting period (e.g. '2023-24')"),
        sa.Column('dataset_version', sa.String(length=50), nullable=True, comment='Version of the dataset'),
        sa.Column('source_file', sa.String(length=255), nullable=True, comment='Name or path of the source file ingested'),
        sa.Column('ingestion_timestamp', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, comment='Timestamp when the dataset was ingested'),
        sa.PrimaryKeyConstraint('source', 'year')
    )

    # 2. Drop reporting_period column from health_metrics
    op.drop_column('health_metrics', 'reporting_period')


def downgrade() -> None:
    # 1. Add reporting_period column back to health_metrics
    op.add_column(
        'health_metrics',
        sa.Column('reporting_period', sa.String(length=50), nullable=True, comment="Original string representing the fiscal year or reporting period (e.g. '2023-24')")
    )

    # 2. Drop dataset_metadata table
    op.drop_table('dataset_metadata')
