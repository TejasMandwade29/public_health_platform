import pytest
from sqlalchemy.orm import Session

from app.models.district import District
from app.models.district_score import DistrictScore
from app.models.health_metric import HealthMetric
from app.scoring.ranker import RankingEngine
from app.scoring.sdi_calculator import SDICalculator


def _ensure_three_districts(db: Session):
    """Helper to ensure we have at least 3 districts in the database for testing."""
    districts = db.query(District).limit(3).all()
    if len(districts) < 3:
        # Create some if they don't exist
        for i in range(len(districts), 3):
            d = District(
                district_name=f"Test District {i}",
                district_code=f"TD{i}",
                state_name="Maharashtra",
            )
            db.add(d)
        db.commit()
        districts = db.query(District).limit(3).all()
    return districts


def test_perfect_ingestion(db: Session):
    """
    1. Perfect Ingestion: Districts with 100% complete metrics are scored and ranked correctly.
    """
    # Clean setup
    db.query(HealthMetric).delete()
    db.query(DistrictScore).delete()
    db.commit()

    districts = _ensure_three_districts(db)
    d1, d2, d3 = districts[0], districts[1], districts[2]

    # District 1: ANC=90.0, Inst=80.0, Immun=70.0
    # Base weight calculation:
    # ANC (0.35): 90.0 * 0.35 = 31.5
    # Inst (0.35): 80.0 * 0.35 = 28.0
    # Immun (0.30): 70.0 * 0.30 = 21.0
    # Total Base SDI = 31.5 + 28.0 + 21.0 = 80.5
    # Completeness = 1.0, Penalty multiplier = 1.0, Final = 80.5
    metrics = [
        HealthMetric(district_id=d1.id, metric_name="delivery_anc_4_or_more_visits_pct", metric_value=90.0, source="hmis", year=2023),
        HealthMetric(district_id=d1.id, metric_name="delivery_institutional_deliveries_pct", metric_value=80.0, source="hmis", year=2023),
        HealthMetric(district_id=d1.id, metric_name="delivery_full_immunization_pct", metric_value=70.0, source="hmis", year=2023),
    ]

    # District 2: ANC=95.0, Inst=95.0, Immun=95.0
    # Total Base SDI = 95.0, Completeness = 1.0, Final = 95.0
    metrics += [
        HealthMetric(district_id=d2.id, metric_name="delivery_anc_4_or_more_visits_pct", metric_value=95.0, source="hmis", year=2023),
        HealthMetric(district_id=d2.id, metric_name="delivery_institutional_deliveries_pct", metric_value=95.0, source="hmis", year=2023),
        HealthMetric(district_id=d2.id, metric_name="delivery_full_immunization_pct", metric_value=95.0, source="hmis", year=2023),
    ]

    # District 3: ANC=60.0, Inst=60.0, Immun=60.0
    # Total Base SDI = 60.0, Completeness = 1.0, Final = 60.0
    metrics += [
        HealthMetric(district_id=d3.id, metric_name="delivery_anc_4_or_more_visits_pct", metric_value=60.0, source="hmis", year=2023),
        HealthMetric(district_id=d3.id, metric_name="delivery_institutional_deliveries_pct", metric_value=60.0, source="hmis", year=2023),
        HealthMetric(district_id=d3.id, metric_name="delivery_full_immunization_pct", metric_value=60.0, source="hmis", year=2023),
    ]

    db.add_all(metrics)
    db.commit()

    engine = RankingEngine(db)
    scores = engine.compute_and_save_ranks(year=2023, methodology_version="sdi_v1.0")

    assert len(scores) == 3

    # Check that sorting/ranks are correct:
    # Rank 1: d2 (95.0)
    # Rank 2: d1 (80.5)
    # Rank 3: d3 (60.0)
    score_map = {s.district_id: s for s in scores}

    assert score_map[d2.id].service_delivery_rank == 1
    assert pytest.approx(score_map[d2.id].service_delivery_index) == 95.0
    assert score_map[d2.id].confidence_score == 1.0

    assert score_map[d1.id].service_delivery_rank == 2
    assert pytest.approx(score_map[d1.id].service_delivery_index) == 80.5
    assert score_map[d1.id].confidence_score == 1.0

    assert score_map[d3.id].service_delivery_rank == 3
    assert pytest.approx(score_map[d3.id].service_delivery_index) == 60.0
    assert score_map[d3.id].confidence_score == 1.0


def test_missing_metrics_option_b(db: Session):
    """
    2. Missing Metrics (Option B): A district missing one metric has its base score
    computed via re-normalized weights, gets a correct confidence penalty (e.g. 0.95 multiplier),
    and is ranked fairly without massive distortion.
    """
    db.query(HealthMetric).delete()
    db.query(DistrictScore).delete()
    db.commit()

    districts = _ensure_three_districts(db)
    d1 = districts[0]

    # District 1: ANC=90.0, Inst=80.0, Immun=None (missing)
    # Reported metrics: ANC (0.35), Inst (0.35) -> Sum = 0.70
    # Re-normalized weights:
    # ANC: 0.35 / 0.70 = 0.5
    # Inst: 0.35 / 0.70 = 0.5
    # Base SDI = 90.0 * 0.5 + 80.0 * 0.5 = 85.0
    # Completeness = 2 / 3 = 0.6667
    # Penalty multiplier = 0.85 + 0.15 * (2/3) = 0.95
    # Final SDI = 85.0 * 0.95 = 80.75
    metrics = [
        HealthMetric(district_id=d1.id, metric_name="delivery_anc_4_or_more_visits_pct", metric_value=90.0, source="hmis", year=2023),
        HealthMetric(district_id=d1.id, metric_name="delivery_institutional_deliveries_pct", metric_value=80.0, source="hmis", year=2023),
    ]

    db.add_all(metrics)
    db.commit()

    calculator = SDICalculator(db)
    score, confidence, components = calculator.calculate_district_sdi(d1.id, year=2023)

    assert pytest.approx(score) == 80.75
    assert pytest.approx(confidence) == 2.0 / 3.0
    assert components["delivery_anc_4_or_more_visits_pct"] == 90.0
    assert components["delivery_institutional_deliveries_pct"] == 80.0
    assert components["delivery_full_immunization_pct"] is None


def test_total_non_reporting(db: Session):
    """
    3. Total Non-Reporting: A district with zero reported metrics is excluded
    from rankings and has no record saved.
    """
    db.query(HealthMetric).delete()
    db.query(DistrictScore).delete()
    db.commit()

    districts = _ensure_three_districts(db)
    d1, d2 = districts[0], districts[1]

    # d1 has no metrics. d2 has metrics.
    metrics = [
        HealthMetric(district_id=d2.id, metric_name="delivery_anc_4_or_more_visits_pct", metric_value=80.0, source="hmis", year=2023),
        HealthMetric(district_id=d2.id, metric_name="delivery_institutional_deliveries_pct", metric_value=80.0, source="hmis", year=2023),
        HealthMetric(district_id=d2.id, metric_name="delivery_full_immunization_pct", metric_value=80.0, source="hmis", year=2023),
    ]

    db.add_all(metrics)
    db.commit()

    engine = RankingEngine(db)
    scores = engine.compute_and_save_ranks(year=2023)

    # Only d2 should have a saved score
    assert len(scores) == 1
    assert scores[0].district_id == d2.id

    # Verify d1 has no saved record
    d1_scores = db.query(DistrictScore).filter_by(district_id=d1.id, year=2023).all()
    assert len(d1_scores) == 0


def test_dense_ranking_ties(db: Session):
    """
    4. Dense Ranking: Correct ranking assignment for matching scores (ties)
    and correct ranking values.
    """
    db.query(HealthMetric).delete()
    db.query(DistrictScore).delete()
    db.commit()

    districts = _ensure_three_districts(db)
    d1, d2, d3 = districts[0], districts[1], districts[2]

    # d1 and d2 have matching scores, d3 has lower
    metrics = [
        HealthMetric(district_id=d1.id, metric_name="delivery_anc_4_or_more_visits_pct", metric_value=80.0, source="hmis", year=2023),
        HealthMetric(district_id=d1.id, metric_name="delivery_institutional_deliveries_pct", metric_value=80.0, source="hmis", year=2023),
        HealthMetric(district_id=d1.id, metric_name="delivery_full_immunization_pct", metric_value=80.0, source="hmis", year=2023),

        HealthMetric(district_id=d2.id, metric_name="delivery_anc_4_or_more_visits_pct", metric_value=80.0, source="hmis", year=2023),
        HealthMetric(district_id=d2.id, metric_name="delivery_institutional_deliveries_pct", metric_value=80.0, source="hmis", year=2023),
        HealthMetric(district_id=d2.id, metric_name="delivery_full_immunization_pct", metric_value=80.0, source="hmis", year=2023),

        HealthMetric(district_id=d3.id, metric_name="delivery_anc_4_or_more_visits_pct", metric_value=70.0, source="hmis", year=2023),
        HealthMetric(district_id=d3.id, metric_name="delivery_institutional_deliveries_pct", metric_value=70.0, source="hmis", year=2023),
        HealthMetric(district_id=d3.id, metric_name="delivery_full_immunization_pct", metric_value=70.0, source="hmis", year=2023),
    ]

    db.add_all(metrics)
    db.commit()

    engine = RankingEngine(db)
    scores = engine.compute_and_save_ranks(year=2023)

    score_map = {s.district_id: s for s in scores}

    # d1 and d2 should be rank 1
    assert score_map[d1.id].service_delivery_rank == 1
    assert score_map[d2.id].service_delivery_rank == 1

    # d3 should be rank 2 (dense rank!)
    assert score_map[d3.id].service_delivery_rank == 2


def test_persistence_and_overwriting(db: Session):
    """
    5. Persistence: Ranks are correctly saved to the DB and overwritten on subsequent runs.
    """
    db.query(HealthMetric).delete()
    db.query(DistrictScore).delete()
    db.commit()

    districts = _ensure_three_districts(db)
    d1 = districts[0]

    # Initial score
    m1 = HealthMetric(district_id=d1.id, metric_name="delivery_anc_4_or_more_visits_pct", metric_value=80.0, source="hmis", year=2023)
    m2 = HealthMetric(district_id=d1.id, metric_name="delivery_institutional_deliveries_pct", metric_value=80.0, source="hmis", year=2023)
    m3 = HealthMetric(district_id=d1.id, metric_name="delivery_full_immunization_pct", metric_value=80.0, source="hmis", year=2023)
    db.add_all([m1, m2, m3])
    db.commit()

    engine = RankingEngine(db)
    scores1 = engine.compute_and_save_ranks(year=2023)
    assert len(scores1) == 1
    assert pytest.approx(scores1[0].service_delivery_index) == 80.0

    # Modify the metric and re-run
    m1.metric_value = 90.0
    db.commit()

    scores2 = engine.compute_and_save_ranks(year=2023)
    assert len(scores2) == 1
    # Base calculation:
    # ANC: 90 * 0.35 = 31.5
    # Inst: 80 * 0.35 = 28.0
    # Immun: 80 * 0.30 = 24.0
    # Sum: 83.5
    assert pytest.approx(scores2[0].service_delivery_index) == 83.5

    # Check database count to ensure overwriting happened (still only 1 row)
    db_rows = db.query(DistrictScore).filter_by(year=2023).all()
    assert len(db_rows) == 1
    assert pytest.approx(db_rows[0].service_delivery_index) == 83.5
