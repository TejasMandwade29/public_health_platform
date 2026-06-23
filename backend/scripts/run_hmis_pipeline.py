import argparse
import logging
import sys
from pathlib import Path

# Add backend to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from etl.config.hmis_config import hmis_config
from etl.pipelines.hmis import HMISPipeline

# Set up logging to stdout
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("scripts.run_hmis_pipeline")


def run_pipeline(file_path: str, year: int) -> None:
    """
    Execute the HMIS ETL pipeline for the specified file and year.
    """
    logger.info(f"Starting HMIS ingestion pipeline for file: {file_path}, year: {year}")
    
    # Check if the file exists
    p = Path(file_path)
    if not p.is_file():
        logger.error(f"Raw HMIS workbook file not found: {file_path}")
        sys.exit(1)
        
    try:
        pipeline = HMISPipeline(config=hmis_config, file_path=str(p.resolve()), year=year)
        pipeline.run()
        logger.info("HMIS ingestion pipeline completed successfully.")
    except Exception as e:
        logger.error(f"HMIS ingestion pipeline failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the HMIS Ingestion Pipeline")
    parser.add_argument(
        "--file",
        type=str,
        default="etl/raw/hmis/HMIS_Itemwise_Monthly_Annual_Report_Maharashtra_2023_24.xlsx",
        help="Path to the raw HMIS Excel workbook"
    )
    parser.add_argument(
        "--year",
        type=int,
        default=2023,
        help="Reporting year for the dataset"
    )
    args = parser.parse_args()
    
    run_pipeline(args.file, args.year)
