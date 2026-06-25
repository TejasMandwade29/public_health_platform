import argparse
import logging
import sys
from pathlib import Path

# Add backend to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import SessionLocal
from app.models.district import District
from app.scoring.ranker import RankingEngine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("scripts.run_scoring")


def run_scoring(year: int, methodology: str) -> None:
    logger.info(f"Running Scoring Engine for year: {year}, methodology: {methodology}")
    db = SessionLocal()
    try:
        engine = RankingEngine(db)
        scores = engine.compute_and_save_ranks(year, methodology)

        if not scores:
            logger.warning(
                f"No scores computed for year {year} and methodology '{methodology}'. "
                "Ensure that HMIS data has been ingested for this year."
            )
            return

        # Fetch district names to print a pretty ranking table
        print("\n" + "=" * 120)
        print(f"DISTRICT SCORES & RANKINGS FOR {year} (Methodology: {methodology})")
        print("=" * 120)
        print(f"{'C-Rank':<6} | {'District Name':<25} | {'Composite':<9} | {'SDI (Rank)':<12} | {'Infra (Rank)':<12} | {'Confidence':<10}")
        print("-" * 120)
        for s in scores:
            district_name = db.query(District).get(s.district_id).district_name
            c_rank = str(s.composite_rank) if s.composite_rank is not None else "N/A"
            comp_val = f"{s.composite_score:.2f}" if s.composite_score is not None else "N/A"
            
            sdi_val = f"{s.service_delivery_index:.2f}" if s.service_delivery_index is not None else "N/A"
            sdi_rank = str(s.service_delivery_rank) if s.service_delivery_rank is not None else "-"
            sdi_display = f"{sdi_val} ({sdi_rank})"
            
            infra_val = f"{s.infrastructure_index:.2f}" if s.infrastructure_index is not None else "N/A"
            infra_rank = str(s.infrastructure_rank) if s.infrastructure_rank is not None else "-"
            infra_display = f"{infra_val} ({infra_rank})"
            
            conf_val = f"{s.confidence_score * 100:.1f}%" if s.confidence_score is not None else "N/A"
            print(f"{c_rank:<6} | {district_name:<25} | {comp_val:<9} | {sdi_display:<12} | {infra_display:<12} | {conf_val:<10}")
        print("=" * 120)
        logger.info(f"Successfully computed and saved scores for {len(scores)} districts.")

        # Fetch and print outliers
        from app.models.outlier_flag import OutlierFlag
        outliers = db.query(OutlierFlag).filter(OutlierFlag.year == year).all()
        if outliers:
            print("\n" + "=" * 90)
            print(f"DETECTED OUTLIERS & ANOMALIES FOR {year}")
            print("=" * 90)
            print(f"{'Type':<25} | {'Severity':<10} | {'District':<20} | {'Deviation (M-Z)':<15} | {'Index Value':<12}")
            print("-" * 90)
            for o in outliers:
                dist_name = db.query(District).get(o.district_id).district_name
                print(f"{o.outlier_type:<25} | {o.severity:<10} | {dist_name:<20} | {o.deviation_score:<+15.2f} | {o.index_value:<12.2f}")
            print("=" * 90)
        else:
            print("\nNo statistical outliers detected for this period.")

    except Exception as e:
        logger.error(f"Scoring calculation failed: {e}", exc_info=True)
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the Composite Health Scoring Engine")
    parser.add_argument(
        "--year",
        type=int,
        default=2023,
        help="Reporting year for which to compute scores"
    )
    parser.add_argument(
        "--methodology",
        type=str,
        default="sdi_v1.0",
        help="Version tag of the scoring formula"
    )
    args = parser.parse_args()

    run_scoring(args.year, args.methodology)
