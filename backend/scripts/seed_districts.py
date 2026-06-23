import logging
import sys
from pathlib import Path

# Add backend to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import SessionLocal
from app.models.district import District
from etl.normalizers import CANONICAL_DISTRICTS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("scripts.seed_districts")


def seed_districts() -> None:
    session = SessionLocal()
    try:
        # Check if districts are already seeded
        existing_count = session.query(District).count()
        if existing_count == 36:
            logger.info("Districts already seeded. Skipping.")
            return
            
        logger.info(f"Seeding {len(CANONICAL_DISTRICTS)} districts...")
        
        # Populate districts
        for idx, district_name in enumerate(CANONICAL_DISTRICTS, 1):
            district_code = f"MH{idx:02d}"
            
            # Check if this specific district already exists
            db_district = session.query(District).filter_by(district_name=district_name).first()
            if not db_district:
                new_district = District(
                    district_name=district_name,
                    district_code=district_code,
                    state_name="Maharashtra"
                )
                session.add(new_district)
                logger.info(f"Added district: {district_name} ({district_code})")
                
        session.commit()
        logger.info("Seeding completed successfully.")
    except Exception as e:
        session.rollback()
        logger.error(f"Error seeding districts: {e}")
        raise e
    finally:
        session.close()


if __name__ == "__main__":
    seed_districts()
