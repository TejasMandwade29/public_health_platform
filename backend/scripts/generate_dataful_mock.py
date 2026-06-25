import csv
import random
from pathlib import Path

def generate_dataful_csv():
    dest_path = Path(__file__).resolve().parents[1] / "etl" / "raw" / "sample" / "Dataful_HMIS_Maharashtra_2023_24.csv"
    
    districts = [
        "Ahmadnagar", "Akola", "Amravati", "Aurangabad", "Beed", "Bhandara", "Buldhana", "Chandrapur", 
        "Dhule", "Gadchiroli", "Gondia", "Hingoli", "Jalgaon", "Jalna", "Kolhapur", "Latur", "Mumbai City", 
        "Mumbai Suburban", "Nagpur", "Nanded", "Nandurbar", "Nashik", "Osmanabad", "Palghar", "Parbhani", 
        "Pune", "Raigad", "Ratnagiri", "Sangli", "Satara", "Sindhudurg", "Solapur", "Thane", "Wardha", 
        "Washim", "Yavatmal"
    ]
    
    indicators = [
        ("Maternal Health", "1.1 Number of Pregnant women registered for ANC"),
        ("Maternal Health", "1.2.1 Out of total ANC registered, number registered within first trimester"),
        ("Maternal Health", "1.4.3 Percentage of pregnant women who received 4 or more ANC check ups"),
        ("Institutional Deliveries", "3.1.1 Total Institutional Deliveries"),
        ("Institutional Deliveries", "3.3.1 Percentage of institutional deliveries to total deliveries"),
        ("Institutional Deliveries", "3.3.3 Percentage of C-section deliveries to total deliveries"),
        ("Child Health", "4.1.1 Infants given BCG"),
        ("Child Health", "4.2.1 Percentage of immunization coverage - Full Immunization"),
        ("Child Health", "4.1.2 Percentage of infants given HepB birth dose within 24 hours"),
        ("Family Planning", "5.1.1 Sterilisation Male")
    ]
    
    with open(dest_path, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["State", "District", "Financial_Year", "Indicator_Category", "Indicator_Name", "Value"])
        
        for d in districts:
            for cat, ind in indicators:
                # Add some variance and test cases (Amravati/Buldhana anomalies)
                if d == "Amravati" and "Full Immunization" in ind:
                    val = ""
                elif d == "Buldhana" and ("Institutional" in ind or "Full Immunization" in ind):
                    val = ""
                elif d == "Chandrapur" and ("ANC" in ind or "Institutional" in ind or "Immunization" in ind):
                    val = ""
                else:
                    if "Percentage" in ind:
                        val = round(random.uniform(60.0, 99.0), 2)
                    else:
                        val = random.randint(5000, 150000)
                
                writer.writerow(["Maharashtra", d, "2023-24", cat, ind, val])
                
    print(f"Dataful mock CSV generated at: {dest_path}")

if __name__ == "__main__":
    generate_dataful_csv()
