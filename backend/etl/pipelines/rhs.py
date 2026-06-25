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
from etl.validators import MetricRegistryValidator

logger = logging.getLogger("etl.pipelines.rhs")

class RHSPipeline(BasePipeline):
    """
    Ingestion pipeline for Rural Health Statistics (RHS) dataset.
    Reads from a wide CSV structure and unpivots it into long EAV format.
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
        Read the RHS CSV file (wide format).
        """
        logger.info(f"Reading RHS CSV from {self.file_path}")
        df = pl.read_csv(self.file_path)
        self.rows_extracted = len(df)
        logger.info(f"Extracted {self.rows_extracted} raw rows from RHS CSV")
        return df

    def transform(self, raw_df: pl.DataFrame) -> pl.DataFrame:
        """
        Unpivot wide columns into an Entity-Attribute-Value (EAV) long format.
        """
        cols = raw_df.columns
        
        # Verify required district column exists
        district_col = self.config.district_column
        if district_col not in cols:
            raise ValueError(f"Required column '{district_col}' not found in {cols}")
                
        # Unpivot dataframe
        value_vars = []
        rename_dict = {}
        for m in self.config.column_mappings:
            if m.source_column in cols:
                value_vars.append(m.source_column)
                rename_dict[m.source_column] = m.metric_key
                
        if not value_vars:
            logger.warning("No value columns found in RHS raw file matching config.")
            schema = {"district_name": pl.Utf8, "metric_name": pl.Utf8, "value": pl.Float64, "reporting_period": pl.Utf8}
            return pl.DataFrame(schema=schema)

        df_long = raw_df.unpivot(
            index=[district_col],
            on=value_vars,
            variable_name="source_metric",
            value_name="Value"
        )
        
        # Drop rows with null values
        df_long = df_long.filter(pl.col("Value").is_not_null())
        
        transformed_records = []
        for row in df_long.iter_rows(named=True):
            metric_key = rename_dict.get(row["source_metric"])
            if not metric_key:
                continue
                
            val = row["Value"]
            if isinstance(val, str):
                val = "".join(c for c in val if c.isdigit() or c == '.')
                if not val:
                    continue
            
            val = float(val)
                
            rec = {
                "district_name": row[district_col],
                "metric_name": metric_key,
                "value": val,
                "reporting_period": str(self.year)
            }
            transformed_records.append(rec)
            
        if not transformed_records:
            schema = {"district_name": pl.Utf8, "metric_name": pl.Utf8, "value": pl.Float64, "reporting_period": pl.Utf8}
            return pl.DataFrame(schema=schema)
            
        curated_long = pl.DataFrame(transformed_records)
        logger.info(f"Transformed to canonical long format: {len(curated_long)} rows")
        return curated_long

    def curate(self, staged_df: pl.DataFrame) -> pl.DataFrame:
        """
        Normalize district names, run MetricRegistryValidator, and compute quality confidence scores.
        """
        if len(staged_df) == 0:
            return pl.DataFrame()

        # 1. Metric registry validation
        validator = MetricRegistryValidator(self.config.dataset_name, metric_column="metric_name")
        issues = validator.validate(staged_df)
        
        for issue in issues:
            if issue.severity == "error":
                raise ValueError(f"Pipeline validation failed: {issue.details}")
                
        # 2. Normalize district names
        normalized_records = []
        
        for row in staged_df.iter_rows(named=True):
            raw_district = row["district_name"]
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
            
            if norm_res.matched and norm_res.canonical:
                rec = {
                    "district_name": norm_res.canonical,
                    "metric_name": row["metric_name"],
                    "metric_value": row["value"],
                    "reporting_period": row["reporting_period"],
                    "confidence_score": assessment.confidence_score,
                }
                normalized_records.append(rec)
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
            districts = session.query(District).all()
            district_id_map = {d.district_name: d.id for d in districts}
            
            records_to_load = []
            for row in curated_df.iter_rows(named=True):
                district_name = row["district_name"]
                if district_name not in district_id_map:
                    continue
                    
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
                
            loaded_count = load_health_metrics(records_to_load, session)
            
            # Load dataset metadata
            reporting_period = str(self.year)
            if "reporting_period" in curated_df.columns and len(curated_df) > 0:
                reporting_period = curated_df["reporting_period"][0]
                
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
            super().run()
            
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
