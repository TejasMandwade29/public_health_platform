import logging
import traceback
from datetime import datetime
from typing import Any

import polars as pl

from app.db.session import SessionLocal
from app.models.district import District
from app.models.etl_run import EtlRun
from etl.config import DatasetConfig
from etl.loaders import load_health_metrics, load_dataset_metadata
from etl.pipelines import BasePipeline
from etl.validators import MetricRegistryValidator, ValidationIssue

logger = logging.getLogger("etl.pipelines.hmis")


class HMISPipeline(BasePipeline):
    """
    Ingestion pipeline for the HMIS dataset.
    """

    def __init__(self, config: DatasetConfig, file_path: str, year: int) -> None:
        super().__init__(config)
        self.file_path = file_path
        self.year = year
        self.file_name = file_path.split("/")[-1].split("\\")[-1]
        self.rows_extracted = 0
        self.rows_loaded = 0

    def extract(self) -> pl.DataFrame:
        """
        Read the raw Excel file and return a Polars DataFrame.
        """
        logger.info(f"Reading HMIS Excel workbook from {self.file_path} using calamine engine")
        try:
            # We set header_row=6 (0-indexed Row 7) so Row 7 is treated as column headers,
            # and all rows before Row 7 are skipped.
            df = pl.read_excel(
                source=self.file_path,
                sheet_name="Report",
                engine="calamine",
                read_options={"header_row": 6}
            )
        except Exception as e:
            logger.warning(f"Failed to read sheet 'Report' with read_options: {e}. Trying alternative read_excel arguments...")
            try:
                df = pl.read_excel(
                    source=self.file_path,
                    sheet_name="Report",
                    engine="calamine",
                    read_options={"skip_rows": 6}
                )
            except Exception as inner_e:
                logger.warning(f"Failed to read sheet 'Report': {inner_e}. Reading first sheet as fallback...")
                df = pl.read_excel(
                    source=self.file_path,
                    engine="calamine",
                    read_options={"header_row": 6}
                )

        
        self.rows_extracted = len(df)
        logger.info(f"Extracted {self.rows_extracted} raw rows from HMIS Excel")
        return df

    def transform(self, raw_df: pl.DataFrame) -> pl.DataFrame:
        """
        Clean raw data: rename columns, unpivot, filter NULLs.
        """
        cols = raw_df.columns
        district_col = self.config.district_column  # "District"
        
        # Ensure district column exists
        if district_col not in cols:
            for c in cols:
                if c.lower() == "district":
                    district_col = c
                    break
        
        if district_col not in cols:
            raise ValueError(f"District column '{self.config.district_column}' not found in raw data columns: {cols}")
        
        # Let's find columns that we need to keep
        mapped_src_cols = [m.source_column for m in self.config.column_mappings]
        
        # Check if mapped source columns are present in df
        present_mapped_cols = [c for c in mapped_src_cols if c in cols]
        
        # Select only District and present mapped columns
        selected_cols = [district_col] + present_mapped_cols
        df = raw_df.select(selected_cols)
        
        # Rename columns to their metric_keys
        rename_dict = {m.source_column: m.metric_key for m in self.config.column_mappings if m.source_column in present_mapped_cols}
        df = df.rename(rename_dict)
        
        # Filter out empty/null district names (e.g. the codes row) and 'State Total' rows
        df = df.filter(
            (pl.col(district_col).is_not_null()) &
            (pl.col(district_col).cast(pl.Utf8).str.strip_chars() != "") &
            (~pl.col(district_col).cast(pl.Utf8).str.to_lowercase().str.contains("total"))
        )

        
        # Melt / unpivot the DataFrame to EAV long format: (District, metric_name, value)
        metric_keys = list(rename_dict.values())
        if not metric_keys:
            logger.warning("No mapped columns present to unpivot!")
            return pl.DataFrame(schema={district_col: pl.Utf8, "metric_name": pl.Utf8, "value": pl.Float64})

        df_long = df.unpivot(
            on=metric_keys,
            index=[district_col],
            variable_name="metric_name",
            value_name="value"
        )
        
        # Clean values: cast to string first, strip non-numeric/non-dot characters (footnotes, asterisks), then cast to Float64
        # We must drop NULL metric values (EAV optimization)
        df_long = df_long.with_columns(
            pl.col("value")
            .cast(pl.Utf8)
            .str.replace_all(r"[^\d\.]", "")  # Strip footnotes/asterisks
            .replace("", None)                # Convert empty string to null
            .cast(pl.Float64)
        )
        
        # Drop NULL metric values (Approved decision: Do not store NULL metric rows in health_metrics)
        df_long = df_long.drop_nulls(subset=["value"])
        
        logger.info(f"Transformed to long format: {len(df_long)} rows (excluding NULLs)")
        return df_long

    def curate(self, staged_df: pl.DataFrame) -> pl.DataFrame:
        """
        Normalize district names, run MetricRegistryValidator, and compute quality confidence scores.
        """
        # 1. Metric registry validation (must hard-fail on unknown metrics)
        validator = MetricRegistryValidator(self.config.dataset_name, metric_column="metric_name")
        issues = validator.validate(staged_df)
        
        # Check for error-severity validation issues (e.g. unknown metric) and hard-fail
        for issue in issues:
            if issue.severity == "error":
                raise ValueError(f"Pipeline validation failed: {issue.details}")
                
        # 2. Normalize district names
        normalized_records = []
        district_col = self.config.district_column
        if district_col not in staged_df.columns:
            for c in staged_df.columns:
                if c.lower() == "district":
                    district_col = c
                    break

        for row in staged_df.iter_rows(named=True):
            raw_district = row[district_col]
            norm_res = self.normalizer.normalize(raw_district)
            
            # Range validation check for quality scoring
            range_violations = 0
            for mapping in self.config.column_mappings:
                if mapping.metric_key == row["metric_name"]:
                    val = row["value"]
                    if mapping.min_value is not None and val < mapping.min_value:
                        range_violations += 1
                    if mapping.max_value is not None and val > mapping.max_value:
                        range_violations += 1
                    break
            
            assessment = self.quality_engine.score_record(
                missing_fields=0,
                normalization_result=norm_res,
                range_violations=range_violations,
                is_duplicate=False
            )
            
            # Only append if we matched the district
            if norm_res.matched and norm_res.canonical:
                normalized_records.append({
                    "district_name": norm_res.canonical,
                    "metric_name": row["metric_name"],
                    "metric_value": row["value"],
                    "confidence_score": assessment.confidence_score,
                })
            else:
                logger.warning(f"Skipping row with unresolved district: {raw_district}")
                
        if not normalized_records:
            return pl.DataFrame()
            
        curated_df = pl.DataFrame(normalized_records)
        logger.info(f"Curated {len(curated_df)} rows for loading")
        return curated_df

    def load(self, curated_df: pl.DataFrame) -> int:
        """
        Load curated health metrics into PostgreSQL.
        """
        if len(curated_df) == 0:
            logger.warning("No records to load.")
            return 0
            
        session = SessionLocal()
        try:
            # Resolve district names to district IDs
            districts = session.query(District).all()
            district_id_map = {d.district_name: d.id for d in districts}
            
            # Map columns to DB records
            records_to_load = []
            for row in curated_df.iter_rows(named=True):
                district_name = row["district_name"]
                if district_name not in district_id_map:
                    logger.error(f"District '{district_name}' not found in database. Skipping.")
                    continue
                    
                # Find unit for this metric_name
                unit = None
                for mapping in self.config.column_mappings:
                    if mapping.metric_key == row["metric_name"]:
                        unit = mapping.unit
                        break
                        
                records_to_load.append({
                    "district_id": district_id_map[district_name],
                    "metric_name": row["metric_name"],
                    "metric_value": row["metric_value"],
                    "unit": unit,
                    "source": self.config.dataset_name,
                    "year": self.year,
                    "confidence_score": row["confidence_score"]
                })
                
            # Perform bulk insert
            loaded_count = load_health_metrics(records_to_load, session)
            
            # Load dataset metadata
            reporting_period = f"{self.year}-{str(self.year+1)[2:]}"
            dataset_version = self.config.extra.get("version", "1.0") if self.config.extra else "1.0"
            
            load_dataset_metadata(
                source=self.config.dataset_name,
                year=self.year,
                reporting_period=reporting_period,
                dataset_version=dataset_version,
                source_file=self.file_name,
                session=session
            )
            
            self.rows_loaded = loaded_count
            return loaded_count
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def run(self) -> None:
        """
        Override run to handle ETL execution tracking in the etl_runs table.
        """
        session = SessionLocal()
        
        # Create running entry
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
        
        logger.info(f"Logged start of ETL run {run_id} for {self.config.dataset_name}")
        
        try:
            # Run the actual pipeline (BasePipeline.run calls extract -> transform -> curate -> load)
            super().run()
            
            # Log success
            session = SessionLocal()
            run_record = session.query(EtlRun).filter_by(id=run_id).one()
            run_record.status = "success"
            run_record.rows_extracted = self.rows_extracted
            run_record.rows_loaded = self.rows_loaded
            run_record.completed_at = datetime.utcnow()
            session.commit()
            session.close()
            logger.info(f"Logged success of ETL run {run_id}")
            
        except Exception as e:
            # Log failure
            session = SessionLocal()
            run_record = session.query(EtlRun).filter_by(id=run_id).one()
            run_record.status = "failed"
            run_record.rows_extracted = self.rows_extracted
            run_record.rows_loaded = self.rows_loaded
            run_record.completed_at = datetime.utcnow()
            run_record.error_message = traceback.format_exc()
            session.commit()
            session.close()
            logger.error(f"ETL run {run_id} failed: {e}")
            raise e
