from typing import List, Dict, Any
from sqlalchemy.orm import Session

from app.models.district import District
from app.models.district_score import DistrictScore
from app.scoring.sdi_calculator import SDICalculator
from app.scoring.infrastructure_calculator import InfrastructureCalculator
from app.scoring.outlier_detector import OutlierDetector


class RankingEngine:
    def __init__(self, db_session: Session):
        self.db = db_session
        self.sdi_calculator = SDICalculator(db_session)
        self.infra_calculator = InfrastructureCalculator(db_session)

    def compute_and_save_ranks(
        self, year: int, methodology_version: str = "sdi_v1.0"
    ) -> List[DistrictScore]:
        """
        Compute SDI, Infrastructure, and Composite scores, apply dense ranking, 
        and save them to the database.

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

        # Pre-compute infrastructure across cohort
        infra_results = self.infra_calculator.compute_all_districts(year)

        for district in districts:
            sdi_score, sdi_conf, sdi_comp = self.sdi_calculator.calculate_district_sdi(
                district.id, year
            )
            
            infra_data = infra_results.get(district.id, {})
            infra_score = infra_data.get("score")
            infra_comp = infra_data.get("components", {})

            # We need at least some data to score the district
            if sdi_score is None and infra_score is None:
                continue

            # Composite Score: 60% SDI, 40% Infra (fallback to single score if one is missing)
            composite_score = 0.0
            if sdi_score is not None and infra_score is not None:
                composite_score = (sdi_score * 0.60) + (infra_score * 0.40)
            elif sdi_score is not None:
                composite_score = sdi_score
            elif infra_score is not None:
                composite_score = infra_score
                
            combined_comp = {}
            if sdi_comp:
                combined_comp.update(sdi_comp)
            if infra_comp:
                combined_comp.update(infra_comp)
                
            # Use average confidence if both exist
            confidences = [c for c in (sdi_conf, infra_data.get("confidence", 0.0)) if c > 0.0]
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

            scored_districts.append({
                "district_id": district.id,
                "sdi_score": sdi_score,
                "infra_score": infra_score,
                "composite_score": composite_score,
                "confidence": avg_confidence,
                "components": combined_comp,
            })

        # Helper to rank based on a specific key
        def _apply_dense_rank(items: List[Dict], score_key: str, rank_key: str):
            # Filter items that have a score
            valid_items = [item for item in items if item[score_key] is not None]
            valid_items.sort(key=lambda x: x[score_key], reverse=True)
            
            current_rank = 0
            last_score = None
            for item in valid_items:
                if last_score is None or item[score_key] != last_score:
                    current_rank += 1
                    last_score = item[score_key]
                item[rank_key] = current_rank
                
            # Set None for items missing this score
            for item in items:
                if item[score_key] is None:
                    item[rank_key] = None

        _apply_dense_rank(scored_districts, "sdi_score", "sdi_rank")
        _apply_dense_rank(scored_districts, "infra_score", "infra_rank")
        _apply_dense_rank(scored_districts, "composite_score", "comp_rank")

        rank_records: List[DistrictScore] = []
        for item in scored_districts:
            score_record = DistrictScore(
                district_id=item["district_id"],
                year=year,
                service_delivery_index=item["sdi_score"],
                infrastructure_index=item["infra_score"],
                composite_score=item["composite_score"],
                composite_rank=item["comp_rank"],
                service_delivery_rank=item["sdi_rank"],
                infrastructure_rank=item["infra_rank"],
                component_scores=item["components"],
                confidence_score=item["confidence"],
                methodology_version=methodology_version,
            )
            rank_records.append(score_record)

        if rank_records:
            self.db.add_all(rank_records)
            self.db.commit()

            # Run outlier detection on composite scores
            detector = OutlierDetector(self.db)
            detector.detect_and_save_outliers(year=year, triggering_index="composite_score")

        return rank_records
