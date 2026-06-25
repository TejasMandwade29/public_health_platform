import logging
import os
import sys
from pathlib import Path

# Add the backend directory to Python path if running script directly
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from etl.config.hmis_config import hmis_config
from etl.pipelines.dataful_hmis import DatafulHMISPipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
    else:
        # Default to the mock Dataful CSV dataset
        file_path = str(Path(__file__).resolve().parents[1] / "etl" / "raw" / "sample" / "Dataful_HMIS_Maharashtra_2023_24.csv")
    
    year = 2023
    
    logger.info(f"Starting Dataful HMIS Pipeline for year {year}")
    logger.info(f"Source file: {file_path}")
    
    p = Path(file_path)
    if not p.exists():
        logger.error(f"File not found: {p}")
        sys.exit(1)
        
    try:
        pipeline = DatafulHMISPipeline(config=hmis_config, file_path=str(p.resolve()), year=year)
        pipeline.run()
        logger.info("Dataful HMIS ingestion pipeline completed successfully.")
    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
