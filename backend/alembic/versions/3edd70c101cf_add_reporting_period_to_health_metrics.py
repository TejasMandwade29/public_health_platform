"""add_reporting_period_to_health_metrics

Revision ID: 3edd70c101cf
Revises: bcb63216c658
Create Date: 2026-06-23 06:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3edd70c101cf'
down_revision: Union[str, None] = 'a366213f6589'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('health_metrics', sa.Column('reporting_period', sa.String(length=50), nullable=True, comment="Original string representing the fiscal year or reporting period (e.g. '2023-24')"))


def downgrade() -> None:
    op.drop_column('health_metrics', 'reporting_period')
