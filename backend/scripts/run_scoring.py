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
        print("\n" + "=" * 90)
        print(f"DISTRICT SCORES & RANKINGS FOR {year} (Methodology: {methodology})")
        print("=" * 90)
        print(f"{'Rank':<5} | {'District Name':<30} | {'SDI Score':<10} | {'Confidence':<10}")
        print("-" * 90)
        for s in scores:
            district_name = db.query(District).get(s.district_id).district_name
            sdi_val = f"{s.service_delivery_index:.2f}" if s.service_delivery_index is not None else "N/A"
            conf_val = f"{s.confidence_score * 100:.1f}%" if s.confidence_score is not None else "N/A"
            print(f"{s.service_delivery_rank:<5} | {district_name:<30} | {sdi_val:<10} | {conf_val:<10}")
        print("=" * 90)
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
