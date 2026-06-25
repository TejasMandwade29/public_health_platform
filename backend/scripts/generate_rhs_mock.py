import csv
import os
import random
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
RAW_RHS_DIR = BACKEND_DIR / "etl" / "raw" / "rhs"
os.makedirs(RAW_RHS_DIR, exist_ok=True)

districts = [
    "Ahilyanagar", "Akola", "Amravati", "Beed", "Bhandara", "Buldhana", "Chandrapur",
    "Chhatrapati Sambhajinagar", "Dharashiv", "Dhule", "Gadchiroli", "Gondia", "Hingoli",
    "Jalgaon", "Jalna", "Kolhapur", "Latur", "Mumbai City", "Mumbai Suburban", "Nagpur",
    "Nanded", "Nandurbar", "Nashik", "Palghar", "Parbhani", "Pune", "Raigad", "Ratnagiri",
    "Sangli", "Satara", "Sindhudurg", "Solapur", "Thane", "Wardha", "Washim", "Yavatmal"
]

with open(RAW_RHS_DIR / "rhs_2023.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow([
        "District", "Year", "infra_sub_center_count", "infra_phc_count", "infra_chc_count",
        "infra_sub_district_hospital_count", "infra_district_hospital_count", 
        "infra_public_bed_count", "infra_doctor_phc_count", "infra_specialist_chc_count"
    ])
    for d in districts:
        writer.writerow([
            d, 2023,
            random.randint(100, 500), random.randint(20, 100), random.randint(5, 20),
            random.randint(1, 5), 1, random.randint(500, 3000), random.randint(15, 90),
            random.randint(2, 15)
        ])
print(f"Successfully generated RHS mock data at {RAW_RHS_DIR / 'rhs_2023.csv'}")
