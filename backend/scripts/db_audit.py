import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text
from app.db.session import SessionLocal

def main():
    db = SessionLocal()

    print("=== 1 & 2. Source Breakdown (SQL Query) ===")
    sql1 = "SELECT source, COUNT(*) FROM health_metrics GROUP BY source;"
    res1 = db.execute(text(sql1)).fetchall()
    for row in res1:
        print(f"Source: {row[0]}, Count: {row[1]}")
        
    print("\n=== Demographics Rows ===")
    sql2 = "SELECT COUNT(*) FROM district_demographics;"
    res2 = db.execute(text(sql2)).scalar()
    print(f"Demographics Count: {res2}")

    print("\n=== 3 & 4. Missing Metrics Analysis ===")
    # Find expected HMIS metrics
    sql3 = """
    SELECT d.district_name, m.metric_name 
    FROM health_metrics m
    JOIN districts d ON m.district_id = d.id
    WHERE m.source = 'hmis'
    """
    hmis_metrics = db.execute(text(sql3)).fetchall()
    
    # We expect 10 metrics for each of the 36 districts
    hmis_expected_names = [
        "delivery_anc_4_or_more_visits_pct",
        "delivery_institutional_deliveries_pct",
        "delivery_full_immunization_pct",
        "mch_anc_registered",
        "mch_anc_first_trimester",
        "mch_institutional_deliveries",
        "mch_immunization_bcg",
        "fp_sterilisation_male",
        "delivery_c_section_pct",
        "mch_immunization_hepb_birth_dose"
    ]
    
    district_names_query = "SELECT district_name FROM districts;"
    districts = [r[0] for r in db.execute(text(district_names_query)).fetchall()]
    
    actual_hmis_dict = {d: [] for d in districts}
    for r in hmis_metrics:
        actual_hmis_dict[r[0]].append(r[1])
        
    missing_metrics = []
    for d in districts:
        for m in hmis_expected_names:
            if m not in actual_hmis_dict[d]:
                missing_metrics.append(f"{d}: {m}")
                
    print(f"Total Missing HMIS Metrics: {len(missing_metrics)}")
    for mm in missing_metrics:
        print(f" - {mm}")

    print("\n=== 5. Top 10 and Bottom 10 Districts ===")
    
    def print_rankings(order_by, label):
        print(f"\n--- Top 10 by {label} ---")
        sql_top = f"""
        SELECT d.district_name, s.{order_by}
        FROM district_scores s
        JOIN districts d ON s.district_id = d.id
        WHERE s.{order_by} IS NOT NULL
        ORDER BY s.{order_by} DESC
        LIMIT 10
        """
        top10 = db.execute(text(sql_top)).fetchall()
        for idx, row in enumerate(top10, 1):
            print(f"{idx}. {row[0]}: {row[1]:.2f}")
            
        print(f"\n--- Bottom 10 by {label} ---")
        sql_bot = f"""
        SELECT d.district_name, s.{order_by}
        FROM district_scores s
        JOIN districts d ON s.district_id = d.id
        WHERE s.{order_by} IS NOT NULL
        ORDER BY s.{order_by} ASC
        LIMIT 10
        """
        bot10 = db.execute(text(sql_bot)).fetchall()
        for idx, row in enumerate(bot10, 1):
            print(f"{idx}. {row[0]}: {row[1]:.2f}")

    print_rankings("service_delivery_index", "Service Delivery Index (SDI)")
    print_rankings("infrastructure_index", "Infrastructure Index")
    print_rankings("composite_score", "Composite Score")
    
    db.close()

if __name__ == "__main__":
    main()
