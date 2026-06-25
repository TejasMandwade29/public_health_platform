import os
import csv
import pytest
from pathlib import Path
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.district import District
from app.models.district_demographic import DistrictDemographic
from app.models.etl_run import EtlRun
from etl.config.demographics_config import demographics_config
from etl.pipelines.demographics import DemographicsPipeline


def create_test_demographics_csvs(
    base_dir: Path,
    include_projections: bool = True,
    include_aadhaar: bool = True,
    projection_missing_districts: list[str] = None,
    aadhaar_missing_districts: list[str] = None,
) -> None:
    base_dir.mkdir(parents=True, exist_ok=True)

    # 1. Census 2011 (Complete)
    census_data = {
        "Ahmadnagar": 4543159,       # historical alias
        "Pune": 9429408,             # normal
        "Osmanabad": 1657576,        # historical alias
        "Gadchiroli": 1072942,       # fallback target
        "Sindhudurg": 849651,        # fallback target
    }
    
    # We populate the rest of the 36 districts to ensure we have a full dataset for testing
    from etl.normalizers import CANONICAL_DISTRICTS
    for d in CANONICAL_DISTRICTS:
        if d not in census_data and d not in ["Ahilyanagar", "Dharashiv"]:
            census_data[d] = 1500000

    with open(base_dir / "census_2011.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["district_name", "population_2011"])
        for name, pop in census_data.items():
            writer.writerow([name, pop])

    # 2. Aadhaar saturated estimates (2023)
    if include_aadhaar:
        with open(base_dir / "aadhaar_estimates_2023.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["district_name", "aadhaar_population"])
            for name, pop in census_data.items():
                if aadhaar_missing_districts and name in aadhaar_missing_districts:
                    continue
                writer.writerow([name, int(pop * 1.18)])

    # 3. Official projections (2023)
    if include_projections:
        with open(base_dir / "official_projections_2023.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["district_name", "projected_population"])
            for name, pop in census_data.items():
                if projection_missing_districts and name in projection_missing_districts:
                    continue
                writer.writerow([name, int(pop * 1.20)])


def test_demographics_pipeline_fallback_hierarchy(tmp_path: Path) -> None:
    db = SessionLocal()
    try:
        # Clear tables before test
        db.query(DistrictDemographic).delete()
        db.query(EtlRun).delete()
        db.commit()

        # Omit specific districts from tiers to test all levels of the hierarchy:
        # - Ahilyanagar: projection=No, aadhaar=Yes -> Fallback to Tier 2 (Aadhaar)
        # - Gadchiroli: projection=No, aadhaar=No -> Fallback to Tier 3 (Census Extrapolated)
        # - Pune: projection=Yes, aadhaar=Yes -> Tier 1 (Projections)
        create_test_demographics_csvs(
            tmp_path,
            include_projections=True,
            include_aadhaar=True,
            projection_missing_districts=["Ahmadnagar", "Gadchiroli"],
            aadhaar_missing_districts=["Gadchiroli"]
        )

        pipeline = DemographicsPipeline(
            config=demographics_config,
            base_dir=str(tmp_path),
            year=2023
        )
        pipeline.run()

        # Check total rows loaded (must be exactly 36)
        total_rows = db.query(DistrictDemographic).filter_by(year=2023).count()
        assert total_rows == 36

        # Fetch districts
        ahilyanagar = db.query(District).filter_by(district_name="Ahilyanagar").one()
        gadchiroli = db.query(District).filter_by(district_name="Gadchiroli").one()
        pune = db.query(District).filter_by(district_name="Pune").one()

        # 1. Verify Pune (Tier 1: Projection)
        pune_demo = db.query(DistrictDemographic).filter_by(district_id=pune.id, year=2023).one()
        assert pune_demo.source == "projection"
        assert pune_demo.confidence == 0.95
        assert "Official Projections" in pune_demo.source_reference
        assert pune_demo.population == int(9429408 * 1.20)

        # 2. Verify Ahilyanagar (Tier 2: Aadhaar - was missing from projection but present in Aadhaar)
        ahilya_demo = db.query(DistrictDemographic).filter_by(district_id=ahilyanagar.id, year=2023).one()
        assert ahilya_demo.source == "aadhaar"
        assert ahilya_demo.confidence == 0.85
        assert "Aadhaar" in ahilya_demo.source_reference
        assert ahilya_demo.population == int(4543159 * 1.18)

        # 3. Verify Gadchiroli (Tier 3: Census Extrapolated - missing from projection and Aadhaar)
        gad_demo = db.query(DistrictDemographic).filter_by(district_id=gadchiroli.id, year=2023).one()
        assert gad_demo.source == "census_extrapolated"
        assert gad_demo.confidence == 0.70
        assert "Growth Projection" in gad_demo.source_reference
        # Math: base * (1.015 ^ 12) = 1072942 * 1.1956 = 1282829
        assert gad_demo.population == 1282829

        # 4. Verify etl_runs log
        etl_run = db.query(EtlRun).filter_by(dataset="census", year=2023).first()
        assert etl_run is not None
        assert etl_run.status == "success"
        assert etl_run.rows_loaded == 36

    finally:
        db.query(DistrictDemographic).delete()
        db.query(EtlRun).delete()
        db.commit()
        db.close()


def test_demographics_pipeline_tier_4_census_raw(tmp_path: Path) -> None:
    db = SessionLocal()
    try:
        # Clear tables
        db.query(DistrictDemographic).delete()
        db.commit()

        # Run for year 2011. Since target year == 2011, it should use Tier 4 Census 2011 Raw Base (no extrapolation)
        create_test_demographics_csvs(tmp_path, include_projections=False, include_aadhaar=False)
        
        pipeline = DemographicsPipeline(
            config=demographics_config,
            base_dir=str(tmp_path),
            year=2011
        )
        pipeline.run()

        pune = db.query(District).filter_by(district_name="Pune").one()
        pune_demo = db.query(DistrictDemographic).filter_by(district_id=pune.id, year=2011).one()
        
        assert pune_demo.source == "census_2011_raw"
        assert pune_demo.confidence == 0.30
        assert pune_demo.population == 9429408
        assert pune_demo.source_reference == "Census 2011 Raw Base"

    finally:
        db.query(DistrictDemographic).delete()
        db.commit()
        db.close()
