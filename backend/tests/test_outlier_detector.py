import pytest
from sqlalchemy.orm import Session

from app.models.district import District
from app.models.district_score import DistrictScore
from app.models.outlier_flag import OutlierFlag
from app.scoring.outlier_detector import OutlierDetector


def _ensure_districts(db: Session, count: int = 5):
    """Helper to ensure we have a set of districts in the DB for testing."""
    districts = db.query(District).limit(count).all()
    if len(districts) < count:
        for i in range(len(districts), count):
            d = District(
                district_name=f"Test District {i}",
                district_code=f"TD{i}",
                state_name="Maharashtra",
            )
            db.add(d)
        db.commit()
        districts = db.query(District).limit(count).all()
    return districts


def test_modified_z_score_math():
    """Verify the Modified Z-Score computation logic."""
    # Test case 1: simple values with known median/mad
    # Values: [10, 12, 11, 9, 20]
    # Sorted: [9, 10, 11, 12, 20] -> Median = 11
    # Absolute deviations: [|9-11|, |10-11|, |11-11|, |12-11|, |20-11|] = [2, 1, 0, 1, 9]
    # Sorted deviations: [0, 1, 1, 2, 9] -> MAD = 1
    # Z-scores:
    # 9:  0.6745 * (9 - 11) / 1 = -1.349
    # 10: 0.6745 * (10 - 11) / 1 = -0.6745
    # 11: 0.6745 * (11 - 11) / 1 = 0
    # 12: 0.6745 * (12 - 11) / 1 = 0.6745
    # 20: 0.6745 * (20 - 11) / 1 = 6.0705
    scores = [10.0, 12.0, 11.0, 9.0, 20.0]
    z_scores = OutlierDetector.calculate_modified_z_scores(scores)
    assert len(z_scores) == 5
    assert pytest.approx(z_scores[0]) == -0.6745
    assert pytest.approx(z_scores[1]) == 0.6745
    assert pytest.approx(z_scores[2]) == 0.0
    assert pytest.approx(z_scores[3]) == -1.349
    assert pytest.approx(z_scores[4]) == 6.0705


def test_modified_z_score_mad_zero_fallback():
    """Verify that when MAD is 0 (identical values), it falls back gracefully."""
    # Values: [10, 10, 10, 10, 20] -> Median = 10
    # Absolute deviations: [0, 0, 0, 0, 10] -> MAD = 0
    # Mean: 12, Mean Absolute Deviation (MeanAD) = (2+2+2+2+8)/5 = 3.2
    # Fallback to MeanAD:
    # Z-score for 20 = 0.6745 * (20 - 10) / 3.2 = 2.1078
    scores = [10.0, 10.0, 10.0, 10.0, 20.0]
    z_scores = OutlierDetector.calculate_modified_z_scores(scores)
    assert len(z_scores) == 5
    assert pytest.approx(z_scores[0]) == 0.0
    assert pytest.approx(z_scores[4]) == 2.1078125


def test_detect_and_save_outliers(db: Session):
    """Verify that outliers are computed, categorized, and persisted correctly."""
    # Clean setup
    db.query(OutlierFlag).delete()
    db.query(DistrictScore).delete()
    db.commit()

    districts = _ensure_districts(db, 5)
    d1, d2, d3, d4, d5 = districts[0], districts[1], districts[2], districts[3], districts[4]

    # Insert mock district scores:
    # d1: score=50.0 (med), conf=1.0
    # d2: score=52.0, conf=1.0
    # d3: score=51.0, conf=1.0
    # d4: score=90.0 (high outlier), conf=1.0 -> positive performance outlier
    # d5: score=20.0 (low outlier), conf=0.5 -> data anomaly
    # Median is 51.0. Absolute deviations: [1, 1, 0, 39, 31]. Sorted: [0, 1, 1, 31, 39] -> MAD = 1.0.
    # d4 Modified Z: 0.6745 * (90 - 51) / 1 = +26.3 -> Severe positive performance
    # d5 Modified Z: 0.6745 * (20 - 51) / 1 = -20.91 -> Severe data anomaly due to confidence < 0.8
    db.add_all([
        DistrictScore(district_id=d1.id, year=2023, service_delivery_index=50.0, composite_score=50.0, composite_rank=3, service_delivery_rank=3, confidence_score=1.0, methodology_version="sdi_v1.0"),
        DistrictScore(district_id=d2.id, year=2023, service_delivery_index=52.0, composite_score=52.0, composite_rank=1, service_delivery_rank=1, confidence_score=1.0, methodology_version="sdi_v1.0"),
        DistrictScore(district_id=d3.id, year=2023, service_delivery_index=51.0, composite_score=51.0, composite_rank=2, service_delivery_rank=2, confidence_score=1.0, methodology_version="sdi_v1.0"),
        DistrictScore(district_id=d4.id, year=2023, service_delivery_index=90.0, composite_score=90.0, composite_rank=1, service_delivery_rank=1, confidence_score=1.0, methodology_version="sdi_v1.0"),
        DistrictScore(district_id=d5.id, year=2023, service_delivery_index=20.0, composite_score=20.0, composite_rank=5, service_delivery_rank=5, confidence_score=0.5, methodology_version="sdi_v1.0"),
    ])
    db.commit()

    detector = OutlierDetector(db)
    flags = detector.detect_and_save_outliers(year=2023)

    # We expect 2 outliers (d4 and d5) because their Z-scores are well above the 2.0 threshold.
    assert len(flags) == 2

    # Map flags by district_id
    flag_map = {f.district_id: f for f in flags}
    assert d4.id in flag_map
    assert d5.id in flag_map

    # Check d4 (Positive performance)
    flag_d4 = flag_map[d4.id]
    assert flag_d4.outlier_type == "performance_positive"
    assert flag_d4.severity == "severe"
    assert pytest.approx(flag_d4.deviation_score) == 26.3055
    assert "positive performance outlier" in flag_d4.explanation

    # Check d5 (Data anomaly because confidence is 0.5 < 0.8)
    flag_d5 = flag_map[d5.id]
    assert flag_d5.outlier_type == "data_anomaly"
    assert flag_d5.severity == "severe"
    assert pytest.approx(flag_d5.deviation_score) == -20.9095
    assert "data anomaly" in flag_d5.explanation
    assert "data reporting confidence is low" in flag_d5.explanation
