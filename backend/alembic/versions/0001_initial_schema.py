"""Initial schema: PostGIS extension, 5 core tables, spatial & analytics indexes.

Revision ID: 0001
Revises: None
Create Date: 2026-06-22

HAND-WRITTEN MIGRATION — DO NOT AUTOGENERATE.

Why this migration is hand-written:
  1. PostGIS geometry columns require exact type syntax:
       geometry(MultiPolygon, 4326)
     Alembic autogenerate renders these as generic sa.Column(Geometry(...))
     which may not produce correct DDL depending on GeoAlchemy2 version.

  2. Spatial indexes must use USING GIST — autogenerate creates standard btree.

  3. The CREATE EXTENSION postgis statement must run before any geometry column
     is defined. Autogenerate doesn't handle extension creation.

  4. CHECK constraints with IN clauses and complex expressions are cleaner
     when explicitly written.

For these reasons, the project policy is: ALL migrations that touch
geometry columns or spatial indexes are hand-written.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ==========================================================================
    # 1. Enable PostGIS extension
    # ==========================================================================
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis;")

    # ==========================================================================
    # 2. districts — Master table (36 Maharashtra districts)
    # ==========================================================================
    op.create_table(
        "districts",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("district_name", sa.String(100), unique=True, nullable=False,
                  comment="Canonical district name (e.g. 'Pune', 'Nandurbar')"),
        sa.Column("district_code", sa.String(10), unique=True, nullable=False,
                  comment="Short alphanumeric code / Census code"),
        sa.Column("state_name", sa.String(50), nullable=False, server_default="Maharashtra",
                  comment="Always 'Maharashtra' for this project scope"),
        sa.Column("population", sa.Integer, nullable=True,
                  comment="Total population from Census or projections"),
        sa.Column("area_sq_km", sa.Float, nullable=True,
                  comment="Geographic area in square kilometres"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # Add PostGIS geometry column explicitly via raw SQL for precise type control
    op.execute("""
        ALTER TABLE districts
        ADD COLUMN geom geometry(MultiPolygon, 4326);

        COMMENT ON COLUMN districts.geom IS
            'District boundary as MultiPolygon in WGS84 (EPSG:4326)';
    """)

    # GIST spatial index — accelerates ST_Contains, ST_Intersects, ST_Within
    # queries used by the map API and any spatial join operations.
    op.execute("""
        CREATE INDEX idx_districts_geom
        ON districts USING GIST (geom);
    """)

    # ==========================================================================
    # 3. health_metrics — EAV storage for district-level indicators
    # ==========================================================================
    op.create_table(
        "health_metrics",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("district_id", sa.Integer,
                  sa.ForeignKey("districts.id", ondelete="CASCADE"), nullable=False,
                  comment="FK to districts table"),
        sa.Column("metric_name", sa.String(100), nullable=False,
                  comment="Machine-readable metric key (e.g. 'phc_count')"),
        sa.Column("metric_value", sa.Float, nullable=True,
                  comment="Numeric value; NULL if data is missing"),
        sa.Column("unit", sa.String(50), nullable=True,
                  comment="Unit: 'count', 'per_lakh', 'percent', etc."),
        sa.Column("source", sa.String(50), nullable=False,
                  comment="Data source: 'hmis', 'nfhs5', 'rhs', 'census'"),
        sa.Column("year", sa.Integer, nullable=False,
                  comment="Reporting year or start year of period"),
        sa.Column("confidence_score", sa.Float, nullable=True, server_default="1.0",
                  comment="Data quality confidence [0.0 – 1.0]"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

        # One metric per district per source per year — prevents duplicate loads
        sa.UniqueConstraint("district_id", "metric_name", "source", "year",
                            name="uq_health_metric_per_district_source_year"),

        # Confidence must be in valid range
        sa.CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0.0 AND confidence_score <= 1.0)",
            name="ck_health_metric_confidence_range"),

        # Year sanity check
        sa.CheckConstraint("year >= 2000 AND year <= 2100",
                           name="ck_health_metric_year_range"),
    )

    # Composite index: most common query pattern is "all metrics for a district"
    op.create_index("idx_health_metrics_district_metric",
                    "health_metrics", ["district_id", "metric_name"])

    # Source filter index: "all data from HMIS" or "all data from NFHS"
    op.create_index("idx_health_metrics_source",
                    "health_metrics", ["source"])

    # ==========================================================================
    # 4. infrastructure_scores — Computed composite access scores
    # ==========================================================================
    op.create_table(
        "infrastructure_scores",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("district_id", sa.Integer,
                  sa.ForeignKey("districts.id", ondelete="CASCADE"), nullable=False,
                  comment="FK to districts table"),
        sa.Column("year", sa.Integer, nullable=False,
                  comment="Year for which the score is computed"),
        sa.Column("score", sa.Float, nullable=False,
                  comment="Overall Infrastructure Access Proxy Score [0–100]"),
        sa.Column("rank", sa.Integer, nullable=True,
                  comment="Rank among 36 districts (1 = best)"),
        sa.Column("percentile", sa.Float, nullable=True,
                  comment="Percentile position [0–100]"),

        # Sub-scores for transparency
        sa.Column("hospital_density_score", sa.Float, nullable=True),
        sa.Column("phc_density_score", sa.Float, nullable=True),
        sa.Column("chc_density_score", sa.Float, nullable=True),
        sa.Column("bed_density_score", sa.Float, nullable=True),
        sa.Column("population_pressure_score", sa.Float, nullable=True),

        sa.Column("methodology_version", sa.String(20), nullable=False, server_default="v1.0",
                  comment="Version tag for the scoring formula"),
        sa.Column("confidence_score", sa.Float, nullable=True,
                  comment="Confidence adjustment [0.0–1.0]"),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

        # One score per district per year per methodology version
        sa.UniqueConstraint("district_id", "year", "methodology_version",
                            name="uq_score_per_district_year_version"),

        sa.CheckConstraint("score >= 0.0 AND score <= 100.0",
                           name="ck_score_range"),
        sa.CheckConstraint("rank IS NULL OR (rank >= 1 AND rank <= 36)",
                           name="ck_rank_range"),
        sa.CheckConstraint("percentile IS NULL OR (percentile >= 0.0 AND percentile <= 100.0)",
                           name="ck_percentile_range"),
        sa.CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0.0 AND confidence_score <= 1.0)",
            name="ck_score_confidence_range"),
    )

    # Dashboard ranking queries: ORDER BY rank
    op.create_index("idx_scores_rank",
                    "infrastructure_scores", ["rank"])

    # District profile lookups
    op.create_index("idx_scores_district",
                    "infrastructure_scores", ["district_id"])

    # ==========================================================================
    # 5. outlier_flags — Infrastructure-outcome mismatches
    # ==========================================================================
    op.create_table(
        "outlier_flags",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("district_id", sa.Integer,
                  sa.ForeignKey("districts.id", ondelete="CASCADE"), nullable=False,
                  comment="FK to districts table"),
        sa.Column("outlier_type", sa.String(50), nullable=False,
                  comment="'good_infra_poor_outcome' or 'poor_infra_good_outcome'"),
        sa.Column("severity", sa.String(20), nullable=False, server_default="medium",
                  comment="'low', 'medium', 'high', 'critical'"),
        sa.Column("metric_name", sa.String(100), nullable=True,
                  comment="Specific outcome metric triggering the flag"),
        sa.Column("infra_score", sa.Float, nullable=True,
                  comment="Infrastructure score at time of detection"),
        sa.Column("outcome_value", sa.Float, nullable=True,
                  comment="Outcome metric value at time of detection"),
        sa.Column("z_score", sa.Float, nullable=True,
                  comment="Statistical z-score measuring deviation"),
        sa.Column("explanation", sa.Text, nullable=True,
                  comment="Human-readable explanation"),
        sa.Column("methodology_version", sa.String(20), nullable=False, server_default="v1.0",
                  comment="Version of the outlier detection algorithm"),
        sa.Column("detected_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

        sa.CheckConstraint(
            "outlier_type IN ('good_infra_poor_outcome', 'poor_infra_good_outcome')",
            name="ck_outlier_type_valid"),
        sa.CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_outlier_severity_valid"),
    )

    # Outlier exploration: filter by type
    op.create_index("idx_outliers_type",
                    "outlier_flags", ["outlier_type"])

    # District-specific outlier lookups
    op.create_index("idx_outliers_district",
                    "outlier_flags", ["district_id"])

    # ==========================================================================
    # 6. data_quality_log — ETL validation audit trail
    # ==========================================================================
    op.create_table(
        "data_quality_log",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("dataset", sa.String(50), nullable=False,
                  comment="Source dataset: 'hmis', 'nfhs5', 'rhs', 'census'"),
        sa.Column("district_name", sa.String(100), nullable=True,
                  comment="District name if issue is district-specific; NULL for dataset-wide"),
        sa.Column("issue_type", sa.String(100), nullable=False,
                  comment="Check identifier: 'missing_value', 'range_violation', etc."),
        sa.Column("severity", sa.String(20), nullable=False, server_default="warning",
                  comment="'info', 'warning', 'error'"),
        sa.Column("details", sa.Text, nullable=True,
                  comment="Human-readable description of the issue"),
        sa.Column("completeness_pct", sa.Float, nullable=True,
                  comment="Percentage of expected fields present [0.0–100.0]"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),

        sa.CheckConstraint("severity IN ('info', 'warning', 'error')",
                           name="ck_dq_severity_valid"),
        sa.CheckConstraint(
            "completeness_pct IS NULL OR (completeness_pct >= 0.0 AND completeness_pct <= 100.0)",
            name="ck_dq_completeness_range"),
    )

    # Quality dashboard queries: filter by dataset + district
    op.create_index("idx_dq_dataset_district",
                    "data_quality_log", ["dataset", "district_name"])

    # Severity filtering for error triage
    op.create_index("idx_dq_severity",
                    "data_quality_log", ["severity"])


def downgrade() -> None:
    """Reverse the initial schema in dependency-safe order."""
    op.drop_table("data_quality_log")
    op.drop_table("outlier_flags")
    op.drop_table("infrastructure_scores")
    op.drop_table("health_metrics")

    # Drop spatial index before dropping table
    op.execute("DROP INDEX IF EXISTS idx_districts_geom;")
    op.drop_table("districts")

    op.execute("DROP EXTENSION IF EXISTS postgis;")
