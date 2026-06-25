import os
import sys
import logging
from pathlib import Path

from app.db.session import SessionLocal
from etl.config.rhs_config import rhs_config
from etl.pipelines.rhs import RHSPipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    backend_dir = Path(__file__).resolve().parents[1]
    raw_path = backend_dir / "etl" / "raw" / "rhs" / "rhs_2023.csv"
    
    if not os.path.exists(raw_path):
        logger.error(f"File not found: {raw_path}")
        logger.info("Please run scripts/generate_rhs_mock.py first.")
        sys.exit(1)
        
    pipeline = RHSPipeline(config=rhs_config, file_path=str(raw_path), year=2023)
    
    try:
        pipeline.run()
        logger.info("RHS Pipeline executed successfully.")
    except Exception as e:
        logger.error(f"RHS Pipeline failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
