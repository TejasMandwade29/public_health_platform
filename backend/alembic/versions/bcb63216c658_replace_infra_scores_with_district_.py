"""replace_infra_scores_with_district_scores

Revision ID: bcb63216c658
Revises: 740d5771a7a5
Create Date: 2026-06-23 05:20:20.814288
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'bcb63216c658'
down_revision: Union[str, None] = '740d5771a7a5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Drop the old infrastructure_scores table
    op.drop_table("infrastructure_scores")

    # 2. Create the new district_scores table
    from sqlalchemy.dialects import postgresql
    op.create_table(
        "district_scores",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("district_id", sa.Integer(), sa.ForeignKey("districts.id", ondelete="CASCADE"), nullable=False, comment="FK to districts table"),
        sa.Column("year", sa.Integer(), nullable=False, comment="Reporting year for computed scores"),
        sa.Column("service_delivery_index", sa.Float(), nullable=True, comment="Computed Service Delivery Index [0-100]"),
        sa.Column("infrastructure_index", sa.Float(), nullable=True, comment="Computed Infrastructure Index [0-100]"),
        sa.Column("composite_score", sa.Float(), nullable=True, comment="Overall composite health score [0-100]"),
        sa.Column("composite_rank", sa.Integer(), nullable=True, comment="Rank among Maharashtra districts (1 = best)"),
        sa.Column("service_delivery_rank", sa.Integer(), nullable=True, comment="Rank among districts for SDI (1 = best)"),
        sa.Column("infrastructure_rank", sa.Integer(), nullable=True, comment="Rank among districts for Infrastructure (1 = best)"),
        sa.Column("component_scores", postgresql.JSONB(astext_type=sa.Text()), nullable=True, comment="Detailed JSON representation of sub-scores"),
        sa.Column("confidence_score", sa.Float(), nullable=True, comment="Confidence adjustment based on completeness [0.0-1.0]"),
        sa.Column("methodology_version", sa.String(length=20), nullable=False, comment="Version tag of the scoring methodology"),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("district_id", "year", "methodology_version", name="uq_district_score_year_version"),
        sa.CheckConstraint("service_delivery_index >= 0.0 AND service_delivery_index <= 100.0", name="ck_sdi_range"),
        sa.CheckConstraint("infrastructure_index >= 0.0 AND infrastructure_index <= 100.0", name="ck_infra_range"),
        sa.CheckConstraint("composite_score >= 0.0 AND composite_score <= 100.0", name="ck_composite_range"),
        sa.CheckConstraint("composite_rank IS NULL OR (composite_rank >= 1 AND composite_rank <= 36)", name="ck_composite_rank_range"),
        sa.CheckConstraint("service_delivery_rank IS NULL OR (service_delivery_rank >= 1 AND service_delivery_rank <= 36)", name="ck_sdi_rank_range"),
        sa.CheckConstraint("infrastructure_rank IS NULL OR (infrastructure_rank >= 1 AND infrastructure_rank <= 36)", name="ck_infra_rank_range"),
        sa.CheckConstraint("confidence_score IS NULL OR (confidence_score >= 0.0 AND confidence_score <= 1.0)", name="ck_confidence_range"),
        sa.CheckConstraint("year >= 2000 AND year <= 2100", name="ck_district_score_year_range")
    )

    # 3. Create indexes
    op.create_index("idx_district_scores_district", "district_scores", ["district_id"])
    op.create_index("idx_district_scores_composite_rank", "district_scores", ["composite_rank"])
    op.create_index("idx_district_scores_sdi_rank", "district_scores", ["service_delivery_rank"])


def downgrade() -> None:
    # 1. Drop new table and indexes
    op.drop_index("idx_district_scores_sdi_rank", table_name="district_scores")
    op.drop_index("idx_district_scores_composite_rank", table_name="district_scores")
    op.drop_index("idx_district_scores_district", table_name="district_scores")
    op.drop_table("district_scores")

    # 2. Recreate original infrastructure_scores table
    op.create_table(
        "infrastructure_scores",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("district_id", sa.Integer(), sa.ForeignKey("districts.id", ondelete="CASCADE"), nullable=False, comment="FK to districts table"),
        sa.Column("year", sa.Integer(), nullable=False, comment="Year for which the score is computed"),
        sa.Column("score", sa.Float(), nullable=False, comment="Overall Infrastructure Access Proxy Score [0–100]"),
        sa.Column("rank", sa.Integer(), nullable=True, comment="Rank among 36 districts (1 = best)"),
        sa.Column("percentile", sa.Float(), nullable=True, comment="Percentile position [0–100]"),
        sa.Column("hospital_density_score", sa.Float(), nullable=True),
        sa.Column("phc_density_score", sa.Float(), nullable=True),
        sa.Column("chc_density_score", sa.Float(), nullable=True),
        sa.Column("bed_density_score", sa.Float(), nullable=True),
        sa.Column("population_pressure_score", sa.Float(), nullable=True),
        sa.Column("methodology_version", sa.String(length=20), server_default="v1.0", nullable=False, comment="Version tag for the scoring formula"),
        sa.Column("confidence_score", sa.Float(), nullable=True, comment="Confidence adjustment [0.0–1.0]"),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("district_id", "year", "methodology_version", name="uq_score_per_district_year_version"),
        sa.CheckConstraint("score >= 0.0 AND score <= 100.0", name="ck_score_range"),
        sa.CheckConstraint("rank IS NULL OR (rank >= 1 AND rank <= 36)", name="ck_rank_range"),
        sa.CheckConstraint("percentile IS NULL OR (percentile >= 0.0 AND percentile <= 100.0)", name="ck_percentile_range"),
        sa.CheckConstraint("confidence_score IS NULL OR (confidence_score >= 0.0 AND confidence_score <= 1.0)", name="ck_score_confidence_range")
    )
    op.create_index("idx_scores_rank", "infrastructure_scores", ["rank"])
    op.create_index("idx_scores_district", "infrastructure_scores", ["district_id"])
