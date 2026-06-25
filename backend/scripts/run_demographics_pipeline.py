import argparse
import logging
import sys
from pathlib import Path

# Add backend to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import SessionLocal
from app.models.district import District
from app.models.district_demographic import DistrictDemographic
from etl.config.demographics_config import demographics_config
from etl.pipelines.demographics import DemographicsPipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("scripts.run_demographics_pipeline")

def run_demographics(year: int) -> None:
    logger.info(f"Starting Demographics Ingestion Pipeline for year {year}")
    
    # Paths
    base_dir = str(Path(__file__).resolve().parents[1] / "etl" / "raw" / "census")
    
    pipeline = DemographicsPipeline(
        config=demographics_config,
        base_dir=base_dir,
        year=year
    )
    
    try:
        pipeline.run()
        
        # Verify and print verification details
        db = SessionLocal()
        try:
            total_records = db.query(DistrictDemographic).filter_by(year=year).count()
            
            # Print beautiful report
            print("\n" + "=" * 95)
            print(f"VERIFICATION REPORT: DISTRICT DEMOGRAPHICS INGESTION FOR {year}")
            print("=" * 95)
            print(f"Total Rows Loaded: {total_records}")
            print("-" * 95)
            print(f"{'District Name':<25} | {'Population':<12} | {'Source Tier':<15} | {'Confidence':<10} | {'Source Reference':<25}")
            print("-" * 95)
            
            # Fetch some representative samples to show different fallback levels:
            # 1. Projections (e.g. Kolhapur)
            # 2. Aadhaar (e.g. Pune)
            # 3. Census Extrapolated (e.g. Gadchiroli)
            # We will list all 36 or a subset. Since 36 is small, let's list all of them to be thorough!
            demos = (
                db.query(DistrictDemographic, District.district_name)
                .join(District, DistrictDemographic.district_id == District.id)
                .filter(DistrictDemographic.year == year)
                .order_by(District.district_name)
                .all()
            )
            
            for demo, dist_name in demos:
                print(
                    f"{dist_name:<25} | "
                    f"{demo.population:<12,} | "
                    f"{demo.source:<15} | "
                    f"{demo.confidence * 100:>8.1f}% | "
                    f"{demo.source_reference:<25}"
                )
            print("=" * 95)
            
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Demographics pipeline run failed: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Demographics Ingestion Pipeline")
    parser.add_argument(
        "--year",
        type=int,
        default=2023,
        help="Target year for demographics ingestion (default: 2023)"
    )
    args = parser.parse_args()
    
    run_demographics(args.year)
