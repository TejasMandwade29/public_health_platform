from app.db.session import SessionLocal
from app.models.district_score import DistrictScore
from app.models.health_metric import HealthMetric
from app.models.outlier_flag import OutlierFlag
from app.models.data_quality_log import DataQualityLog
from sqlalchemy import text

def clear_db():
    db = SessionLocal()
    try:
        db.execute(text("TRUNCATE TABLE outlier_flags RESTART IDENTITY CASCADE"))
        db.execute(text("TRUNCATE TABLE district_scores RESTART IDENTITY CASCADE"))
        db.execute(text("TRUNCATE TABLE health_metrics RESTART IDENTITY CASCADE"))
        db.execute(text("TRUNCATE TABLE dataset_metadata RESTART IDENTITY CASCADE"))
        db.execute(text("TRUNCATE TABLE data_quality_log RESTART IDENTITY CASCADE"))
        db.commit()
        print("Successfully truncated tables.")
    except Exception as e:
        db.rollback()
        print(f"Error truncating tables: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    clear_db()
