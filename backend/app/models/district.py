"""
District model — Master table for Maharashtra's 36 districts.

WHY THIS TABLE EXISTS:
  Every other table references a district. This is the single source of truth
  for district identity, including its spatial boundary (geometry).

WHY GEOMETRY IS STORED HERE (not in a separate table):
  With only 36 rows, the performance argument for separating geometry is moot.
  Storing geom inline avoids a JOIN on every map query, keeps the schema simpler,
  and matches the user's explicit request to keep geometry in the districts table.
"""

from geoalchemy2 import Geometry
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    func,
)

from app.models.base import Base


class District(Base):
    __tablename__ = "districts"

    id = Column(Integer, primary_key=True, autoincrement=True)

    # --- Identity ---
    district_name = Column(
        String(100), unique=True, nullable=False,
        comment="Canonical district name (e.g. 'Pune', 'Nandurbar')"
    )
    district_code = Column(
        String(10), unique=True, nullable=False,
        comment="Short alphanumeric code / Census code for the district"
    )
    state_name = Column(
        String(50), nullable=False, default="Maharashtra",
        comment="Always 'Maharashtra' for this project scope"
    )

    # --- Demographics (populated by Census ETL) ---
    population = Column(
        Integer, nullable=True,
        comment="Total population from Census or Registrar General projections"
    )
    area_sq_km = Column(
        Float, nullable=True,
        comment="Geographic area in square kilometres"
    )

    # --- Spatial ---
    geom = Column(
        Geometry(geometry_type="MULTIPOLYGON", srid=4326),
        nullable=True,
        comment="District boundary as MultiPolygon in WGS84 (EPSG:4326)"
    )

    # --- Audit ---
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(),
        onupdate=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<District(id={self.id}, name='{self.district_name}')>"
