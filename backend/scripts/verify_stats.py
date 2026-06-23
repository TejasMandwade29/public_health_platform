import json
import statistics
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.models.district import District
from app.models.district_score import DistrictScore
from app.models.outlier_flag import OutlierFlag
from app.scoring.outlier_detector import OutlierDetector

def verify():
    db: Session = SessionLocal()
    
    # 1. Fetch all SDI scores for 2023
    scores = db.query(DistrictScore, District).join(District).filter(
        DistrictScore.year == 2023,
        DistrictScore.service_delivery_index != None
    ).all()
    
    if not scores:
        print("No scores found for 2023")
        return
        
    sdi_values = [s.DistrictScore.service_delivery_index for s in scores]
    
    # Calculate Median and MAD manually to verify
    median = statistics.median(sdi_values)
    abs_devs = [abs(x - median) for x in sdi_values]
    mad = statistics.median(abs_devs)
    mean_ad = statistics.mean(abs_devs)
    
    print(f"1. State Median SDI for 2023: {median}")
    print(f"2. MAD Value: {mad}")
    print(f"3. Mean Absolute Deviation: {mean_ad}")
    
    print("\n--- Outlier Flags Analysis ---")
    outliers = db.query(OutlierFlag, District).join(District).filter(
        OutlierFlag.year == 2023,
        OutlierFlag.triggering_index == "service_delivery_index"
    ).all()
    
    outlier_dict = {o.District.district_name: o.OutlierFlag for o in outliers}
    
    print("\n4. Full Table:")
    print(f"{'District Name':<30} | {'SDI':<8} | {'Mod Z':<8} | {'Conf':<6} | {'Outlier Type'}")
    print("-" * 80)
    
    for score_record, district in sorted(scores, key=lambda x: x.District.district_name):
        name = district.district_name
        sdi = score_record.service_delivery_index
        conf = score_record.confidence_score
        
        # calculate z-score based on formula
        if mad > 0:
            divisor = mad
        elif mean_ad > 0:
            divisor = mean_ad
        else:
            divisor = 1.0 # fallback
            
        z_score = (0.6745 * (sdi - median)) / divisor
        
        # match outlier flag
        flag = outlier_dict.get(name)
        flag_type = flag.outlier_type if flag else "None"
        z_score_db = flag.deviation_score if flag else z_score
        
        print(f"{name:<30} | {sdi:<8.2f} | {z_score_db:<8.2f} | {conf:<6.2f} | {flag_type}")
        
        if name == "Akola":
            print(f"\n[Akola Math]")
            print(f"sdi={sdi}, median={median}, mad={mad}, mean_ad={mean_ad}, divisor={divisor}")
            print(f"Math: 0.6745 * ({sdi} - {median}) / {divisor} = {z_score}")

    db.close()

if __name__ == "__main__":
    verify()
