"""create_district_demographics_table

Revision ID: b612fa12e480
Revises: 92ab7c4ed07c
Create Date: 2026-06-23 08:07:43.067777
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'b612fa12e480'
down_revision: Union[str, None] = '92ab7c4ed07c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'district_demographics',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('district_id', sa.Integer(), nullable=False, comment='FK to districts table'),
        sa.Column('year', sa.Integer(), nullable=False, comment='The year of the population estimate'),
        sa.Column('population', sa.Integer(), nullable=False, comment='Absolute population count'),
        sa.Column('source', sa.String(length=50), nullable=False, comment="Source identifier (e.g. 'projection', 'aadhaar', 'census_extrapolated', 'census_2011_raw')"),
        sa.Column('source_reference', sa.String(length=255), nullable=False, comment="Specific publication or document reference (e.g. 'RGI 2020 Report')"),
        sa.Column('confidence', sa.Float(), nullable=False, comment='Confidence/reliability score [0.0-1.0]'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint('confidence >= 0.0 AND confidence <= 1.0', name='ck_demographics_confidence_range'),
        sa.CheckConstraint('population > 0', name='ck_demographics_population_positive'),
        sa.CheckConstraint('year >= 2000 AND year <= 2100', name='ck_demographics_year_range'),
        sa.ForeignKeyConstraint(['district_id'], ['districts.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('district_id', 'year', name='uq_district_demographics_district_year')
    )


def downgrade() -> None:
    op.drop_table('district_demographics')
