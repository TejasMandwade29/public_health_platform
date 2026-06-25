import csv
import os
from pathlib import Path

# Resolve path relative to script location to ensure it works on host and inside Docker
BACKEND_DIR = Path(__file__).resolve().parents[1]
RAW_CENSUS_DIR = BACKEND_DIR / "etl" / "raw" / "census"

census_2011_data = {
    "Ahilyanagar": 4543159,
    "Akola": 1813906,
    "Amravati": 2888445,
    "Beed": 2585049,
    "Bhandara": 1200334,
    "Buldhana": 2586258,
    "Chandrapur": 2204307,
    "Chhatrapati Sambhajinagar": 3701282,
    "Dharashiv": 1657576,
    "Dhule": 2050862,
    "Gadchiroli": 1072942,
    "Gondia": 1322507,
    "Hingoli": 1177345,
    "Jalgaon": 4229917,
    "Jalna": 1959046,
    "Kolhapur": 3876001,
    "Latur": 2454196,
    "Mumbai City": 3085411,
    "Mumbai Suburban": 9356962,
    "Nagpur": 4653570,
    "Nanded": 3361292,
    "Nandurbar": 1648295,
    "Nashik": 6107187,
    "Palghar": 2990000,
    "Parbhani": 1811738,
    "Pune": 9429408,
    "Raigad": 2634200,
    "Ratnagiri": 1615069,
    "Sangli": 2822143,
    "Satara": 3003741,
    "Sindhudurg": 849651,
    "Solapur": 4317756,
    "Thane": 8070148,
    "Wardha": 1300774,
    "Washim": 1197160,
    "Yavatmal": 2773844
}

# 1. Write census_2011.csv (Complete baseline)
os.makedirs(RAW_CENSUS_DIR, exist_ok=True)
with open(os.path.join(RAW_CENSUS_DIR, "census_2011.csv"), "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["district_name", "population_2011"])
    for name, pop in census_2011_data.items():
        writer.writerow([name, pop])

# 2. Write aadhaar_estimates_2023.csv
# Omit Gadchiroli and Sindhudurg to force them to fall back to Tier 3 (Census + Extrapolation)
with open(os.path.join(RAW_CENSUS_DIR, "aadhaar_estimates_2023.csv"), "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["district_name", "aadhaar_population"])
    for name, pop in census_2011_data.items():
        if name in ["Gadchiroli", "Sindhudurg"]:
            continue
        # Standard estimation (roughly 18% growth over 12 years)
        writer.writerow([name, int(pop * 1.18)])

# 3. Write official_projections_2023.csv
# Omit Pune, Thane, Nashik, Mumbai City, Mumbai Suburban to force them to fall back to Tier 2 (Aadhaar)
with open(os.path.join(RAW_CENSUS_DIR, "official_projections_2023.csv"), "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["district_name", "projected_population"])
    for name, pop in census_2011_data.items():
        if name in ["Pune", "Thane", "Nashik", "Mumbai City", "Mumbai Suburban", "Gadchiroli", "Sindhudurg"]:
            continue
        # Standard projection (roughly 20% growth over 12 years)
        writer.writerow([name, int(pop * 1.20)])

print(f"Successfully generated demographic mock files in {RAW_CENSUS_DIR}")
