import os
import logging
import polars as pl
from typing import Any
from datetime import datetime

from app.db.session import SessionLocal
from app.models.district import District
from app.models.district_demographic import DistrictDemographic
from app.models.etl_run import EtlRun
from etl.config import DatasetConfig
from etl.pipelines import BasePipeline
from etl.loaders import load_dataset_metadata

logger = logging.getLogger("etl.pipelines.demographics")

class DemographicsPipeline(BasePipeline):
    """
    ETL pipeline for demographics / population data.
    Enforces the strict fallback hierarchy for population denominators:
      1. Official Projections (confidence = 0.95)
      2. Aadhaar active saturation registrations (confidence = 0.85)
      3. Census 2011 + decadal growth rate mathematical extrapolation (confidence = 0.70)
      4. Census 2011 raw base values (confidence = 0.30)
    """

    def __init__(self, config: DatasetConfig, base_dir: str, year: int) -> None:
        super().__init__(config)
        self.base_dir = base_dir
        self.year = year
        self.rows_extracted = 0
        self.rows_loaded = 0
        self.file_name = f"demographics_fallback_hierarchy_{year}"

    def extract(self) -> dict[str, Any]:
        """
        Extract demographics datasets: Census 2011 (always required as base),
        Aadhaar estimates, and Official projections if available.
        """
        data = {}

        # 1. Census 2011 (Baseline - MUST exist)
        census_path = os.path.join(self.base_dir, "census_2011.csv")
        if not os.path.exists(census_path):
            raise FileNotFoundError(f"Census 2011 baseline file not found at: {census_path}")
        logger.info(f"Reading Census 2011 baseline from {census_path}")
        data["census_2011"] = pl.read_csv(census_path)
        self.rows_extracted += len(data["census_2011"])

        # 2. Aadhaar saturation estimates for the target year
        aadhaar_path = os.path.join(self.base_dir, f"aadhaar_estimates_{self.year}.csv")
        if os.path.exists(aadhaar_path):
            logger.info(f"Reading Aadhaar estimates from {aadhaar_path}")
            data["aadhaar"] = pl.read_csv(aadhaar_path)
            self.rows_extracted += len(data["aadhaar"])
        else:
            logger.warning(f"Aadhaar estimates not found at {aadhaar_path}. Skipping.")
            data["aadhaar"] = None

        # 3. Official projections for the target year
        projections_path = os.path.join(self.base_dir, f"official_projections_{self.year}.csv")
        if os.path.exists(projections_path):
            logger.info(f"Reading Official projections from {projections_path}")
            data["projections"] = pl.read_csv(projections_path)
            self.rows_extracted += len(data["projections"])
        else:
            logger.warning(f"Official projections not found at {projections_path}. Skipping.")
            data["projections"] = None

        return data

    def validate(self, raw_dfs: dict[str, Any]) -> list[Any]:
        """
        Override parent validation since raw_dfs is a dictionary of DataFrames,
        not a single DataFrame.
        """
        return []

    def transform(self, raw_dfs: dict[str, Any]) -> pl.DataFrame:
        """
        Merge raw dataframes by applying the strict demographic fallback logic
        and normalize district names.
        """
        census_map = {}
        for row in raw_dfs["census_2011"].iter_rows(named=True):
            cleaned_dist = self.normalizer.normalize(row["district_name"])
            if cleaned_dist.matched and cleaned_dist.canonical:
                census_map[cleaned_dist.canonical] = float(row["population_2011"])

        aadhaar_map = {}
        if raw_dfs["aadhaar"] is not None:
            for row in raw_dfs["aadhaar"].iter_rows(named=True):
                cleaned_dist = self.normalizer.normalize(row["district_name"])
                if cleaned_dist.matched and cleaned_dist.canonical:
                    aadhaar_map[cleaned_dist.canonical] = float(row["aadhaar_population"])

        projection_map = {}
        if raw_dfs["projections"] is not None:
            for row in raw_dfs["projections"].iter_rows(named=True):
                cleaned_dist = self.normalizer.normalize(row["district_name"])
                if cleaned_dist.matched and cleaned_dist.canonical:
                    projection_map[cleaned_dist.canonical] = float(row["projected_population"])

        # Fetch canonical district list from normalizer (to ensure we process all 36)
        from etl.normalizers import CANONICAL_DISTRICTS

        records = []
        for district in CANONICAL_DISTRICTS:
            population = None
            source = None
            source_ref = None
            confidence = None

            # Apply Fallback Hierarchy
            # Tier 1: Official Projections
            if district in projection_map:
                population = projection_map[district]
                source = "projection"
                source_ref = f"Official Projections {self.year} (RGI/MoHFW)"
                confidence = 0.95
                logger.debug(f"District {district}: Matched Tier 1 (Projections)")

            # Tier 2: Aadhaar Active Saturations
            elif district in aadhaar_map:
                population = aadhaar_map[district]
                source = "aadhaar"
                source_ref = f"UIDAI Aadhaar Saturation Report {self.year}"
                confidence = 0.85
                logger.debug(f"District {district}: Matched Tier 2 (Aadhaar)")

            # Tier 3: Census 2011 + decadal growth rate mathematical extrapolation (1.5% p.a. average)
            elif district in census_map and self.year > 2011:
                years_diff = self.year - 2011
                base_pop = census_map[district]
                population = round(base_pop * ((1.015) ** years_diff))
                source = "census_extrapolated"
                source_ref = f"Census 2011 + State Growth Projection (1.5% p.a. extrapolated to {self.year})"
                confidence = 0.70
                logger.info(f"District {district}: Fallback to Tier 3 (Census + 1.5% Extrapolation)")

            # Tier 4: Census 2011 Raw Base (Fall back to raw 2011 if year <= 2011 or missing extrapolation)
            elif district in census_map:
                population = census_map[district]
                source = "census_2011_raw"
                source_ref = "Census 2011 Raw Base"
                confidence = 0.30
                logger.warning(f"District {district}: Fallback to Tier 4 (Raw Census 2011)")

            else:
                # Critical check: Every district MUST have a population value
                raise ValueError(f"Could not resolve any demographic value for district: {district}")

            records.append({
                "district_name": district,
                "year": self.year,
                "population": int(population),
                "source": source,
                "source_reference": source_ref,
                "confidence": confidence
            })

        return pl.DataFrame(records)

    def curate(self, staged_df: pl.DataFrame) -> pl.DataFrame:
        """
        Validate completeness of districts and ensure constraints are met.
        """
        if len(staged_df) != 36:
            raise ValueError(f"Demographics curation failed: expected 36 districts, got {len(staged_df)}")

        # Validate constraints
        for row in staged_df.iter_rows(named=True):
            if row["population"] <= 0:
                raise ValueError(f"Population constraint violated for {row['district_name']}: {row['population']}")
            if not (0.0 <= row["confidence"] <= 1.0):
                raise ValueError(f"Confidence score out of range for {row['district_name']}: {row['confidence']}")
            if not (2000 <= row["year"] <= 2100):
                raise ValueError(f"Year out of bounds for {row['district_name']}: {row['year']}")

        logger.info(f"Curated demographics successfully for 36 districts.")
        return staged_df

    def load(self, curated_df: pl.DataFrame) -> int:
        """
        Load demographics into the district_demographics table.
        Uses a transactional replace flow for safety and clean idempotence.
        """
        session = SessionLocal()
        try:
            # 1. Fetch district name to ID map
            districts = session.query(District).all()
            district_id_map = {d.district_name: d.id for d in districts}

            # 2. Clear existing entries for this year
            deleted_count = session.query(DistrictDemographic).filter_by(year=self.year).delete()
            if deleted_count > 0:
                logger.info(f"Cleared {deleted_count} existing demographic entries for year {self.year}")

            # 3. Insert new records
            loaded_count = 0
            for row in curated_df.iter_rows(named=True):
                district_name = row["district_name"]
                if district_name not in district_id_map:
                    raise ValueError(f"District name '{district_name}' not found in districts table registry!")

                demo_record = DistrictDemographic(
                    district_id=district_id_map[district_name],
                    year=self.year,
                    population=row["population"],
                    source=row["source"],
                    source_reference=row["source_reference"],
                    confidence=row["confidence"]
                )
                session.add(demo_record)
                loaded_count += 1

            session.commit()
            logger.info(f"Successfully loaded {loaded_count} district demographics for year {self.year}")

            # 4. Load dataset metadata
            load_dataset_metadata(
                source=self.config.dataset_name,
                year=self.year,
                reporting_period=str(self.year),
                dataset_version="1.0",
                source_file=self.file_name,
                session=session
            )

            self.rows_loaded = loaded_count
            return loaded_count
        except Exception as e:
            session.rollback()
            logger.error(f"Error loading district demographics: {e}")
            raise e
        finally:
            session.close()

    def run(self) -> None:
        """
        Execute pipeline inside run log flow.
        """
        session = SessionLocal()
        
        run_record = EtlRun(
            dataset=self.config.dataset_name,
            year=self.year,
            file_name=self.file_name,
            status="running",
            started_at=datetime.utcnow()
        )
        session.add(run_record)
        session.commit()
        
        run_id = run_record.id
        session.close()
        
        logger.info(f"Logged start of demographics ETL run {run_id}")
        
        try:
            super().run()
            
            session = SessionLocal()
            run_record = session.query(EtlRun).filter_by(id=run_id).one()
            run_record.status = "success"
            run_record.rows_extracted = self.rows_extracted
            run_record.rows_loaded = self.rows_loaded
            run_record.completed_at = datetime.utcnow()
            session.commit()
            session.close()
            logger.info(f"Logged success of demographics ETL run {run_id}")
            
        except Exception as e:
            session = SessionLocal()
            run_record = session.query(EtlRun).filter_by(id=run_id).one()
            run_record.status = "failed"
            run_record.rows_extracted = self.rows_extracted
            run_record.rows_loaded = self.rows_loaded
            run_record.completed_at = datetime.utcnow()
            run_record.error_message = str(e)
            session.commit()
            session.close()
            logger.error(f"Demographics ETL run {run_id} failed: {e}")
            raise e
