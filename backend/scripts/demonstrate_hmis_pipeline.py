import os
import sys
import logging
from pathlib import Path
from datetime import datetime

# Add backend to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import xlsxwriter
from app.db.session import SessionLocal
from app.models.district import District
from app.models.etl_run import EtlRun
from app.models.health_metric import HealthMetric
from etl.config.hmis_config import hmis_config
from etl.pipelines.hmis import HMISPipeline
from scripts.seed_districts import seed_districts

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("demonstrate_hmis_pipeline")


def create_demo_excel(file_path: str) -> None:
    workbook = xlsxwriter.Workbook(file_path)
    worksheet = workbook.add_worksheet("Report")

    # Write metadata headers (rows 0 to 5)
    worksheet.write(0, 0, "HMIS Itemwise Monthly/Annual Report")
    worksheet.write(1, 0, "State: Maharashtra")
    worksheet.write(2, 0, "Reporting Period: April 2099 - March 2100")
    worksheet.write(3, 0, "")
    worksheet.write(4, 0, "Maternal & Child Health")
    worksheet.write(5, 0, "ANC & Immunization Services")

    # Column headers at row 7 (index 6)
    headers = [
        "District",
        "1.1 Number of Pregnant women registered for ANC",
        "1.2.1 Out of total ANC registered, number registered within first trimester",
        "3.1.1 Total Institutional Deliveries",
        "4.1.1 Infants given BCG",
        "5.1.1 Sterilisation Male",
    ]

    for col_idx, header in enumerate(headers):
        worksheet.write(6, col_idx, header)

    # Write row 8 (index 7) - data codes
    codes = ["", "1.1", "1.2.1", "3.1.1", "4.1.1", "5.1.1"]
    for col_idx, code in enumerate(codes):
        worksheet.write(7, col_idx, code)

    # Write data rows (Row 9 onwards, index 8+)
    data = [
        ["Ahmednagar", 15000, 13000, 11000, 10500, 200],       # Ahmadnagar alias (maps to Ahilyanagar)
        ["Aurangabad", 9200, None, 8000, 7800, 110],          # Aurangabad alias (maps to Chhatrapati Sambhajinagar), has Null value
        ["Pune", 30000, 27000, 25000, 24500, 450],            # Exact canonical name match
        ["Osmanabad", 6200, 5800, 5000, 4900, 75],            # Osmanabad alias (maps to Dharashiv)
        ["Nasik", 14000, 12000, 11500, 11000, 180],           # Nasik spelling correction alias (maps to Nashik)
        ["Maharashtra Total", 74400, 57800, 60500, 58700, 1015], # State Total row (must be skipped)
    ]

    for row_idx, row_data in enumerate(data, start=8):
        row = list(row_data)
        for col_idx, val in enumerate(row):
            if val is not None:
                worksheet.write(row_idx, col_idx, val)
            else:
                worksheet.write_blank(row_idx, col_idx, "")

    workbook.close()
    logger.info(f"Created demo Excel file at: {file_path}")


def run_demo() -> None:
    # 1. Ensure districts are seeded
    seed_districts()

    db = SessionLocal()
    try:
        # Clear existing demo runs and metrics for year 2099 to keep runs clean
        db.query(HealthMetric).filter_by(source="hmis", year=2099).delete()
        db.query(EtlRun).filter_by(dataset="hmis", year=2099).delete()
        db.commit()

        # 2. Setup paths and file
        raw_dir = Path(__file__).resolve().parents[1] / "etl" / "raw" / "hmis"
        raw_dir.mkdir(parents=True, exist_ok=True)
        file_path = raw_dir / "HMIS_Itemwise_Monthly_Annual_Report_Maharashtra_2099_00.xlsx"
        
        create_demo_excel(str(file_path))

        # 3. Run Pipeline
        logger.info("Executing HMIS Pipeline...")
        pipeline = HMISPipeline(config=hmis_config, file_path=str(file_path), year=2099)
        pipeline.run()

        # 4. Query ETL run log
        etl_run = db.query(EtlRun).filter_by(dataset="hmis", year=2099).one()
        print("\n" + "=" * 60)
        print("1. ETL RUN LOG ENTRY CREATED")
        print("=" * 60)
        print(f"ID: {etl_run.id}")
        print(f"Dataset: {etl_run.dataset}")
        print(f"Year: {etl_run.year}")
        print(f"File Name: {etl_run.file_name}")
        print(f"Status: {etl_run.status}")
        print(f"Rows Extracted: {etl_run.rows_extracted}")
        print(f"Rows Loaded: {etl_run.rows_loaded}")
        print(f"Started At: {etl_run.started_at}")
        print(f"Completed At: {etl_run.completed_at}")
        print(f"Error Message: {etl_run.error_message}")
        print("=" * 60)

        # 5. Query loaded Health Metrics
        metrics = (
            db.query(HealthMetric)
            .join(District)
            .filter(HealthMetric.year == 2099, HealthMetric.source == "hmis")
            .order_by(District.district_name, HealthMetric.metric_name)
            .all()
        )

        print("\n" + "=" * 80)
        print("2. HEALTH METRIC ROWS INSERTED (SAMPLE OF FIRST 15 ROWS)")
        print("=" * 80)
        print(f"{'District Name':<30} | {'Metric Name':<35} | {'Value':<10} | {'Confidence'}")
        print("-" * 80)
        for m in metrics[:15]:
            # Load the district object to print the canonical name
            district_name = db.query(District).get(m.district_id).district_name
            print(f"{district_name:<30} | {m.metric_name:<35} | {m.metric_value:<10} | {m.confidence_score}")
        print("=" * 80)
        print(f"Total metrics loaded: {len(metrics)}")
        
        # Verify that Aurangabad's null value was indeed dropped (should only have 4 metrics, not 5)
        sambhajinagar = db.query(District).filter_by(district_name="Chhatrapati Sambhajinagar").one()
        s_metrics = db.query(HealthMetric).filter_by(district_id=sambhajinagar.id, year=2099).all()
        print(f"\nVerification: Chhatrapati Sambhajinagar (Aurangabad) has {len(s_metrics)} metrics.")
        print("Missing metric 'anc_registered_first_trimester' was dropped as null.")

        # Clean up file
        if file_path.exists():
            file_path.unlink()
            logger.info("Cleaned up demo Excel file.")

    except Exception as e:
        logger.error(f"Demo failed: {e}", exc_info=True)
    finally:
        db.close()


if __name__ == "__main__":
    run_demo()
