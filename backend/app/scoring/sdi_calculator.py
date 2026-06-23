from typing import Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session
from app.models.health_metric import HealthMetric


class SDICalculator:
    # Weights for the three core metrics
    BASE_WEIGHTS = {
        "delivery_anc_4_or_more_visits_pct": 0.35,
        "delivery_institutional_deliveries_pct": 0.35,
        "delivery_full_immunization_pct": 0.30,
    }

    def __init__(self, db_session: Session):
        self.db = db_session

    def calculate_district_sdi(
        self, district_id: int, year: int
    ) -> Tuple[Optional[float], float, Dict[str, Optional[float]]]:
        """
        Calculate the Service Delivery Index (SDI) for a single district and year.
        Uses Option B: Re-normalized weights and confidence penalty.

        Returns:
            Tuple containing:
            - final_sdi (float or None): Bounded [0.0, 100.0] or None if all metrics are missing.
            - confidence_score (float): Completeness fraction [0.0, 1.0].
            - component_scores (dict): Dictionary of metric name to value or None.
        """
        # Fetch existing metrics for this district, year and source 'hmis'
        metrics = (
            self.db.query(HealthMetric)
            .filter(
                HealthMetric.district_id == district_id,
                HealthMetric.year == year,
                HealthMetric.source == "hmis",
                HealthMetric.metric_name.in_(self.BASE_WEIGHTS.keys()),
            )
            .all()
        )

        # Store metric values in a dictionary
        metric_values: Dict[str, Optional[float]] = {
            name: None for name in self.BASE_WEIGHTS.keys()
        }
        for metric in metrics:
            if metric.metric_value is not None:
                metric_values[metric.metric_name] = metric.metric_value

        # Calculate reported counts and sum of weights
        reported_metrics = {
            name: val for name, val in metric_values.items() if val is not None
        }
        reported_count = len(reported_metrics)

        # Completeness fraction is reported_count / total expected metrics (3)
        confidence_score = reported_count / 3.0

        if reported_count == 0:
            return None, 0.0, metric_values

        # Option B: Re-normalize weights
        sum_reported_base_weights = sum(
            self.BASE_WEIGHTS[name] for name in reported_metrics.keys()
        )

        base_sdi = 0.0
        for name, value in reported_metrics.items():
            normalized_weight = self.BASE_WEIGHTS[name] / sum_reported_base_weights
            base_sdi += value * normalized_weight

        # Apply confidence penalty: Final_Score = Base_Score * (0.85 + 0.15 * Completeness_Fraction)
        penalty_multiplier = 0.85 + 0.15 * confidence_score
        final_sdi = base_sdi * penalty_multiplier

        # Ensure index is bounded [0.0, 100.0]
        final_sdi = max(0.0, min(100.0, final_sdi))

        return final_sdi, confidence_score, metric_values
