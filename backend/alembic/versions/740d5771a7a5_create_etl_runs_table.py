"""create_etl_runs_table

Revision ID: 740d5771a7a5
Revises: 0001
Create Date: 2026-06-22 21:04:50.426605
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '740d5771a7a5'
down_revision: Union[str, None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "etl_runs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dataset", sa.String(length=50), nullable=False, comment="Source dataset identifier (e.g. 'hmis', 'nfhs5', 'rhs', 'census')"),
        sa.Column("year", sa.Integer(), nullable=False, comment="Reporting year processed"),
        sa.Column("file_name", sa.String(length=255), nullable=False, comment="Name of the file processed"),
        sa.Column("status", sa.String(length=20), server_default="running", nullable=False, comment="Execution status: 'running', 'success', 'failed'"),
        sa.Column("rows_extracted", sa.Integer(), nullable=True, comment="Number of rows read from raw source"),
        sa.Column("rows_loaded", sa.Integer(), nullable=True, comment="Number of rows loaded into target tables"),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment="Timestamp when pipeline execution started"),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True, comment="Timestamp when pipeline execution finished"),
        sa.Column("error_message", sa.Text(), nullable=True, comment="Error message / traceback if execution failed"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("status IN ('running', 'success', 'failed')", name="ck_etl_run_status_valid"),
        sa.CheckConstraint("year >= 2000 AND year <= 2100", name="ck_etl_run_year_range")
    )
    op.create_index("idx_etl_runs_dataset_status", "etl_runs", ["dataset", "status"])


def downgrade() -> None:
    op.drop_index("idx_etl_runs_dataset_status", table_name="etl_runs")
    op.drop_table("etl_runs")

