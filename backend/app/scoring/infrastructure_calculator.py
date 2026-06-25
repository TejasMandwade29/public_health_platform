from typing import Dict, Any, Tuple, Optional, List
from sqlalchemy.orm import Session
from collections import defaultdict
import math

from app.models.health_metric import HealthMetric
from app.models.district_demographic import DistrictDemographic
from app.models.district import District

def percentile(data: List[float], p: float) -> float:
    """Calculate the p-th percentile of a list of numbers."""
    if not data:
        return 0.0
    sorted_data = sorted(data)
    k = (len(sorted_data) - 1) * p
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_data[int(k)]
    d0 = sorted_data[int(f)] * (c - k)
    d1 = sorted_data[int(c)] * (k - f)
    return d0 + d1

class InfrastructureCalculator:
    # Base weights mapped from the methodology
    BASE_WEIGHTS = {
        "infra_sub_center_count": 15.0,
        "infra_phc_count": 15.0,
        "infra_chc_count": 15.0,
        "infra_public_bed_count": 15.0,
        "infra_doctor_phc_count": 15.0,
        "infra_specialist_chc_count": 15.0,
    }

    def __init__(self, db_session: Session):
        self.db = db_session

    def compute_all_districts(self, year: int) -> Dict[int, Dict[str, Any]]:
        """
        Compute Infrastructure Index for all districts for a given year.
        Uses Winsorized Min-Max scaling across the cohort.
        
        Returns:
            Dict mapping district_id -> {
                "score": float,
                "confidence": float,
                "components": Dict[str, float] (normalized density values)
            }
        """
        districts = self.db.query(District).all()
        district_ids = [d.id for d in districts]

        # Fetch demographics
        demographics = self.db.query(DistrictDemographic).filter(
            DistrictDemographic.year == year
        ).all()
        pop_map = {d.district_id: d.population for d in demographics}

        # Fetch health metrics
        metrics = self.db.query(HealthMetric).filter(
            HealthMetric.year == year,
            HealthMetric.source == "rhs",
            HealthMetric.metric_name.in_(self.BASE_WEIGHTS.keys())
        ).all()

        # Build raw structure: district_id -> metric_name -> count
        raw_data = defaultdict(dict)
        for m in metrics:
            if m.metric_value is not None:
                raw_data[m.district_id][m.metric_name] = m.metric_value

        # Step 1: Normalize to Density (per 1 lakh population)
        density_data = defaultdict(dict)
        metric_values_across_cohort = defaultdict(list)

        for d_id in district_ids:
            pop = pop_map.get(d_id)
            if not pop or pop <= 0:
                continue

            for metric_name in self.BASE_WEIGHTS.keys():
                raw_count = raw_data[d_id].get(metric_name)
                if raw_count is not None:
                    density = (raw_count / pop) * 100000.0
                    density_data[d_id][metric_name] = density
                    metric_values_across_cohort[metric_name].append(density)

        # Step 2: Winsorized Min-Max Scaling (5th and 95th percentiles)
        scaled_data = defaultdict(dict)
        bounds = {}

        for metric_name, vals in metric_values_across_cohort.items():
            if not vals:
                bounds[metric_name] = (0.0, 1.0)
                continue
            
            p05 = percentile(vals, 0.05)
            p95 = percentile(vals, 0.95)
            bounds[metric_name] = (p05, p95)

        for d_id, metrics_dict in density_data.items():
            for metric_name, density in metrics_dict.items():
                p05, p95 = bounds[metric_name]
                
                # Winsorize
                capped_val = max(p05, min(p95, density))
                
                # Min-Max Scale to 0-100
                if p95 == p05:
                    scaled_val = 100.0 if capped_val > 0 else 0.0
                else:
                    scaled_val = ((capped_val - p05) / (p95 - p05)) * 100.0
                    
                scaled_data[d_id][metric_name] = scaled_val

        # Step 3: Weighted Aggregation & Confidence
        results = {}
        total_expected = len(self.BASE_WEIGHTS)

        for d_id in district_ids:
            d_scaled = scaled_data.get(d_id, {})
            reported_count = len(d_scaled)
            confidence_score = reported_count / total_expected if total_expected > 0 else 0.0
            
            if reported_count == 0:
                results[d_id] = {
                    "score": None,
                    "confidence": 0.0,
                    "components": {k: None for k in self.BASE_WEIGHTS.keys()}
                }
                continue

            # Re-normalize weights
            sum_reported_base_weights = sum(
                self.BASE_WEIGHTS[m] for m in d_scaled.keys()
            )

            base_index = 0.0
            for m_name, s_val in d_scaled.items():
                normalized_weight = self.BASE_WEIGHTS[m_name] / sum_reported_base_weights
                base_index += s_val * normalized_weight

            # Confidence penalty
            penalty_multiplier = 0.85 + 0.15 * confidence_score
            final_index = base_index * penalty_multiplier
            final_index = max(0.0, min(100.0, final_index))

            # Store final components for debugging/transparency
            final_components = {k: None for k in self.BASE_WEIGHTS.keys()}
            for m_name, d_val in density_data.get(d_id, {}).items():
                final_components[f"density_{m_name}"] = d_val
                
            for m_name, s_val in d_scaled.items():
                final_components[f"scaled_{m_name}"] = s_val

            results[d_id] = {
                "score": final_index,
                "confidence": confidence_score,
                "components": final_components
            }

        return results
