import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text
from app.db.session import SessionLocal
import math

def percentile(data, p):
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

def winsorize_min_max(values_dict):
    """Takes dict of district_id -> val, applies winsorized min-max, returns dict."""
    vals = list(values_dict.values())
    if not vals:
        return {}
    p05 = percentile(vals, 0.05)
    p95 = percentile(vals, 0.95)
    
    scaled = {}
    for d_id, val in values_dict.items():
        capped = max(p05, min(p95, val))
        if p95 == p05:
            scaled[d_id] = 100.0 if capped > 0 else 0.0
        else:
            scaled[d_id] = ((capped - p05) / (p95 - p05)) * 100.0
    return scaled, p05, p95

def main():
    db = SessionLocal()

    # Base weights
    base_weights = {
        "infra_sub_center_count": 15.0,
        "infra_phc_count": 15.0,
        "infra_chc_count": 15.0,
        "infra_public_bed_count": 15.0,
        "infra_doctor_phc_count": 15.0,
        "infra_specialist_chc_count": 15.0,
    }

    target_districts = ["Sindhudurg", "Pune", "Mumbai Suburban", "Thane", "Nagpur"]

    print("=== 1 & 2. Raw Metrics & Intermediate Calculations ===")
    
    # Get district IDs
    d_rows = db.execute(text("SELECT id, district_name FROM districts;")).fetchall()
    d_map = {r[1]: r[0] for r in d_rows}
    id_to_name = {r[0]: r[1] for r in d_rows}
    
    # Get populations
    pop_rows = db.execute(text("SELECT district_id, population FROM district_demographics WHERE year = 2023;")).fetchall()
    pops = {r[0]: r[1] for r in pop_rows}
    
    # Get RHS metrics
    metrics_query = """
    SELECT district_id, metric_name, metric_value 
    FROM health_metrics 
    WHERE year = 2023 AND source = 'rhs' AND metric_name IN :m_names
    """
    m_names = tuple(base_weights.keys())
    metrics_rows = db.execute(text(metrics_query), {"m_names": m_names}).fetchall()
    
    raw_data = {r[0]: {} for r in d_rows}
    for r in metrics_rows:
        raw_data[r[0]][r[1]] = r[2]
        
    # Simulate current method
    density_across_cohort = {m: {} for m in base_weights.keys()}
    raw_across_cohort = {m: {} for m in base_weights.keys()}
    log_across_cohort = {m: {} for m in base_weights.keys()}
    
    for d_id in id_to_name.keys():
        pop = pops.get(d_id, 1)
        for m in base_weights.keys():
            val = raw_data[d_id].get(m, 0)
            raw_across_cohort[m][d_id] = val
            density_across_cohort[m][d_id] = (val / pop) * 100000.0
            log_across_cohort[m][d_id] = val / math.log(pop) if pop > 1 else 0

    scaled_density = {m: winsorize_min_max(density_across_cohort[m])[0] for m in base_weights.keys()}
    scaled_raw = {m: winsorize_min_max(raw_across_cohort[m])[0] for m in base_weights.keys()}
    scaled_log = {m: winsorize_min_max(log_across_cohort[m])[0] for m in base_weights.keys()}
    
    bounds_density = {m: winsorize_min_max(density_across_cohort[m])[1:] for m in base_weights.keys()}

    for target in target_districts:
        d_id = d_map[target]
        pop = pops[d_id]
        print(f"\nDistrict: {target} (Pop: {pop:,})")
        print(f"{'Metric':<30} | {'Raw':<6} | {'Per-Lakh':<8} | {'p05':<8} | {'p95':<8} | {'Scaled(%)':<10} | {'Contribution'}")
        
        total_score = 0
        for m in base_weights.keys():
            raw = raw_across_cohort[m][d_id]
            density = density_across_cohort[m][d_id]
            p05, p95 = bounds_density[m]
            
            capped = max(p05, min(p95, density))
            scaled = scaled_density[m][d_id]
            
            weight = base_weights[m] / sum(base_weights.values())
            contrib = scaled * weight
            total_score += contrib
            
            print(f"{m:<30} | {raw:<6.1f} | {density:<8.2f} | {p05:<8.2f} | {p95:<8.2f} | {scaled:<10.2f} | {contrib:.2f}")
        
        print(f"Final Base Index: {total_score:.2f}")
        # Confidence penalty is 1.0 because all 6 metrics are present
        print(f"Final Infrastructure Index: {total_score:.2f}")

    print("\n=== 5 & 6. Simulation & Rank Comparison ===")
    
    scores_density = {}
    scores_raw = {}
    scores_log = {}
    
    for d_id in id_to_name.keys():
        s_den = sum(scaled_density[m][d_id] * (1.0/6.0) for m in base_weights.keys())
        s_raw = sum(scaled_raw[m][d_id] * (1.0/6.0) for m in base_weights.keys())
        s_log = sum(scaled_log[m][d_id] * (1.0/6.0) for m in base_weights.keys())
        scores_density[d_id] = s_den
        scores_raw[d_id] = s_raw
        scores_log[d_id] = s_log

    def get_ranks(scores_dict):
        sorted_d = sorted(scores_dict.items(), key=lambda x: x[1], reverse=True)
        return {d_id: (rank + 1, score) for rank, (d_id, score) in enumerate(sorted_d)}

    ranks_density = get_ranks(scores_density)
    ranks_raw = get_ranks(scores_raw)
    ranks_log = get_ranks(scores_log)

    print(f"{'District':<25} | {'Per-Lakh (Curr) Rank':<22} | {'Raw Counts Rank':<20} | {'Log-Scaled Rank':<20}")
    print("-" * 90)
    for target in target_districts:
        d_id = d_map[target]
        r_den, s_den = ranks_density[d_id]
        r_raw, s_raw = ranks_raw[d_id]
        r_log, s_log = ranks_log[d_id]
        print(f"{target:<25} | #{r_den:<2} ({s_den:.2f})           | #{r_raw:<2} ({s_raw:.2f})         | #{r_log:<2} ({s_log:.2f})")
    
    print("\nOther Notable Districts:")
    other_targets = ["Gadchiroli", "Palghar", "Amravati"]
    for target in other_targets:
        d_id = d_map[target]
        r_den, s_den = ranks_density[d_id]
        r_raw, s_raw = ranks_raw[d_id]
        r_log, s_log = ranks_log[d_id]
        print(f"{target:<25} | #{r_den:<2} ({s_den:.2f})           | #{r_raw:<2} ({s_raw:.2f})         | #{r_log:<2} ({s_log:.2f})")
        
    db.close()

if __name__ == "__main__":
    main()
