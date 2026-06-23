from typing import List
from sqlalchemy.orm import Session
from app.models.district import District
from app.models.district_score import DistrictScore
from app.models.outlier_flag import OutlierFlag


class OutlierDetector:
    """
    Outlier Detection Engine.
    Computes Modified Z-Scores for district scores to flag anomalies,
    integrates confidence scores, and generates explanatory narratives.
    """

    def __init__(self, db: Session):
        self.db = db

    def detect_and_save_outliers(
        self, year: int, triggering_index: str = "service_delivery_index"
    ) -> List[OutlierFlag]:
        """
        Calculates Modified Z-Scores for the specified index for all districts in a given year,
        filters outliers based on thresholds, generates explanations, and saves/updates them in the DB.
        """
        # 1. Fetch all district scores for the given year
        district_scores = self.db.query(DistrictScore).filter(
            DistrictScore.year == year
        ).all()

        if not district_scores:
            return []

        # 2. Extract values
        district_ids = []
        index_values = []
        confidence_scores = []

        for ds in district_scores:
            val = getattr(ds, triggering_index, None)
            if val is not None:
                district_ids.append(ds.district_id)
                index_values.append(val)
                confidence_scores.append(ds.confidence_score)

        if len(district_ids) < 3:
            # Not enough data to compute statistics (need at least 3 data points)
            return []

        # 3. Calculate modified Z-scores
        z_scores = self.calculate_modified_z_scores(index_values)

        # Fetch district names mapping
        districts = self.db.query(District).filter(District.id.in_(district_ids)).all()
        district_names = {d.id: d.district_name for d in districts}

        # Delete existing flags for this year and index to overwrite/update
        self.db.query(OutlierFlag).filter(
            OutlierFlag.year == year,
            OutlierFlag.triggering_index == triggering_index
        ).delete()
        self.db.commit()

        outliers = []
        for d_id, val, conf, z in zip(district_ids, index_values, confidence_scores, z_scores):
            abs_z = abs(z)
            if abs_z <= 2.0:
                continue  # Not an outlier (threshold is 2.0)

            # Categorize severity and outlier type
            severity = "severe" if abs_z > 2.5 else "moderate"

            if conf < 0.80:
                outlier_type = "data_anomaly"
            else:
                outlier_type = "performance_positive" if z > 0 else "performance_negative"

            district_name = district_names.get(d_id, f"District {d_id}")
            explanation = self.generate_explanation(
                district_name=district_name,
                outlier_type=outlier_type,
                severity=severity,
                z_score=z,
                index_value=val,
                confidence_score=conf,
                triggering_index=triggering_index
            )

            flag = OutlierFlag(
                district_id=d_id,
                year=year,
                outlier_type=outlier_type,
                severity=severity,
                triggering_index=triggering_index,
                index_value=val,
                deviation_score=z,
                confidence_score=conf,
                explanation=explanation,
                methodology_version="v1.0"
            )
            self.db.add(flag)
            outliers.append(flag)

        self.db.commit()
        return outliers

    @staticmethod
    def calculate_median(values: List[float]) -> float:
        if not values:
            return 0.0
        sorted_vals = sorted(values)
        n = len(sorted_vals)
        mid = n // 2
        if n % 2 == 1:
            return sorted_vals[mid]
        else:
            return (sorted_vals[mid - 1] + sorted_vals[mid]) / 2.0

    @classmethod
    def calculate_mad(cls, values: List[float], median: float) -> float:
        if not values:
            return 0.0
        abs_deviations = [abs(x - median) for x in values]
        return cls.calculate_median(abs_deviations)

    @classmethod
    def calculate_modified_z_scores(cls, values: List[float]) -> List[float]:
        if not values:
            return []
        med = cls.calculate_median(values)
        mad = cls.calculate_mad(values, med)

        # Scale factor for normal distribution consistency is 0.6745
        if mad > 1e-9:
            return [0.6745 * (x - med) / mad for x in values]

        # Fallback to Mean Absolute Deviation if MAD is 0
        mean_val = sum(values) / len(values)
        mean_ad = sum(abs(x - mean_val) for x in values) / len(values)

        if mean_ad > 1e-9:
            return [0.6745 * (x - med) / mean_ad for x in values]
        else:
            return [0.0 for _ in values]

    @staticmethod
    def generate_explanation(
        district_name: str,
        outlier_type: str,
        severity: str,
        z_score: float,
        index_value: float,
        confidence_score: float,
        triggering_index: str
    ) -> str:
        index_name_clean = triggering_index.replace("_", " ").title()
        dir_word = "above" if z_score > 0 else "below"

        if outlier_type == "data_anomaly":
            return (
                f"{district_name} is flagged as a {severity} data anomaly. "
                f"Its {index_name_clean} of {index_value:.2f} deviates significantly from the state median "
                f"by {z_score:+.2f} standardized units. However, because its data reporting confidence is low "
                f"({confidence_score * 100.0:.1f}%), this deviation is flagged as a potential data reporting anomaly "
                f"rather than a validated performance difference."
            )
        elif outlier_type == "performance_positive":
            return (
                f"{district_name} is flagged as a {severity} positive performance outlier. "
                f"Its {index_name_clean} of {index_value:.2f} is exceptionally high, "
                f"deviating {z_score:+.2f} standardized units {dir_word} the state median. "
                f"This performance is validated by a high data reporting confidence of {confidence_score * 100.0:.1f}%."
            )
        elif outlier_type == "performance_negative":
            return (
                f"{district_name} is flagged as a {severity} negative performance outlier. "
                f"Its {index_name_clean} of {index_value:.2f} is critically low, "
                f"deviating {z_score:+.2f} standardized units {dir_word} the state median. "
                f"This performance is validated by a high data reporting confidence of {confidence_score * 100.0:.1f}%."
            )
        return (
            f"{district_name} is flagged as an outlier for {index_name_clean} with a deviation of {z_score:+.2f}."
        )
