from typing import List
from sqlalchemy.orm import Session

from app.models.district import District
from app.models.district_score import DistrictScore
from app.scoring.sdi_calculator import SDICalculator
from app.scoring.outlier_detector import OutlierDetector


class RankingEngine:
    def __init__(self, db_session: Session):
        self.db = db_session
        self.calculator = SDICalculator(db_session)

    def compute_and_save_ranks(
        self, year: int, methodology_version: str = "sdi_v1.0"
    ) -> List[DistrictScore]:
        """
        Compute SDI scores, apply dense ranking, and save them to the database.
        Districts with 0 completeness are excluded from rankings.

        Returns:
            List[DistrictScore]: Saved score records.
        """
        # Delete existing scores for the same year and methodology
        self.db.query(DistrictScore).filter(
            DistrictScore.year == year,
            DistrictScore.methodology_version == methodology_version,
        ).delete(synchronize_session=False)

        districts = self.db.query(District).all()
        scored_districts = []

        for district in districts:
            score, confidence, components = self.calculator.calculate_district_sdi(
                district.id, year
            )

            # Skip districts with no data / zero confidence
            if confidence == 0.0 or score is None:
                continue

            scored_districts.append({
                "district_id": district.id,
                "score": score,
                "confidence": confidence,
                "components": components,
            })

        # Sort districts by score descending
        scored_districts.sort(key=lambda x: x["score"], reverse=True)

        # Apply dense ranking:
        # Districts with matching scores get the exact same rank.
        # The next rank is strictly sequential.
        rank_records: List[DistrictScore] = []
        current_rank = 0
        last_score = None

        for idx, item in enumerate(scored_districts):
            if last_score is None or item["score"] != last_score:
                current_rank += 1
                last_score = item["score"]

            score_record = DistrictScore(
                district_id=item["district_id"],
                year=year,
                service_delivery_index=item["score"],
                infrastructure_index=None,  # RHS not implemented yet
                composite_score=item["score"],  # Layer 3 fallback to SDI
                composite_rank=current_rank,
                service_delivery_rank=current_rank,
                infrastructure_rank=None,
                component_scores=item["components"],
                confidence_score=item["confidence"],
                methodology_version=methodology_version,
            )
            rank_records.append(score_record)

        if rank_records:
            self.db.add_all(rank_records)
            self.db.commit()

            # Run outlier detection on the newly saved scores
            detector = OutlierDetector(self.db)
            detector.detect_and_save_outliers(year=year, triggering_index="service_delivery_index")

        return rank_records

