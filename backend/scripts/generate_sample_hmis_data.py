import sys
import logging
from pathlib import Path

# Add backend to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import xlsxwriter
from etl.normalizers import CANONICAL_DISTRICTS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("scripts.generate_sample_hmis_data")


def main():
    dest_path = (
        Path(__file__).resolve().parents[1]
        / "etl"
        / "raw"
        / "sample"
        / "HMIS_Itemwise_Monthly_Annual_Report_Maharashtra_2023_24_MOCK.xlsx"
    )
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    
    prod_path = (
        Path(__file__).resolve().parents[1]
        / "etl"
        / "raw"
        / "hmis"
        / "HMIS_Itemwise_Monthly_Annual_Report_Maharashtra_2023_24.xlsx"
    )
    if dest_path == prod_path:
        raise ValueError("CRITICAL: Safeguard prevented overwriting the production dataset path.")

    workbook = xlsxwriter.Workbook(str(dest_path))
    worksheet = workbook.add_worksheet("Report")

    # Write metadata headers
    worksheet.write(0, 0, "HMIS Itemwise Monthly/Annual Report")
    worksheet.write(1, 0, "State: Maharashtra")
    worksheet.write(2, 0, "Reporting Period: April 2023 - March 2024")
    worksheet.write(3, 0, "")
    worksheet.write(4, 0, "Maternal & Child Health")
    worksheet.write(5, 0, "ANC & Immunization Services")

    # Column headers at row 7 (index 6)
    headers = [
        "District",
        "1.1 Number of Pregnant women registered for ANC",
        "1.2.1 Out of total ANC registered, number registered within first trimester",
        "3.1.1 Total Institutional Deliveries",
        "4.1.1 Infants given BCG",
        "5.1.1 Sterilisation Male",
        "1.4.3 Percentage of pregnant women who received 4 or more ANC check ups",
        "3.3.1 Percentage of institutional deliveries to total deliveries",
        "4.2.1 Percentage of immunization coverage - Full Immunization",
        "3.3.3 Percentage of C-section deliveries to total deliveries",
        "4.1.2 Percentage of infants given HepB birth dose within 24 hours",
    ]

    for col_idx, header in enumerate(headers):
        worksheet.write(6, col_idx, header)

    # Codes row at row 8 (index 7)
    codes = ["", "1.1", "1.2.1", "3.1.1", "4.1.1", "5.1.1", "1.4.3", "3.3.1", "4.2.1", "3.3.3", "4.1.2"]
    for col_idx, code in enumerate(codes):
        worksheet.write(7, col_idx, code)

    # Generate data rows starting from row 9 (index 8)
    row_idx = 8
    for idx, d_name in enumerate(CANONICAL_DISTRICTS):
        # Let's introduce some missing metric variations to test Option B:
        if d_name == "Amravati":
            # Missing Full Immunization (3rd core metric)
            anc = 75.0
            inst = 70.0
            immun = None
        elif d_name == "Buldhana":
            # Missing Institutional Deliveries and Full Immunization
            anc = 80.0
            inst = None
            immun = None
        elif d_name == "Chandrapur":
            # Excluded: Missing all three core metrics
            anc = None
            inst = None
            immun = None
        else:
            # Complete data
            anc = round(80.0 + (idx % 15) * 1.2, 2)
            inst = round(75.0 + (idx % 12) * 1.5, 2)
            immun = round(70.0 + (idx % 10) * 2.0, 2)

        # Other non-core metrics
        anc_reg = 10000 + idx * 50
        anc_trim = 8000 + idx * 40
        inst_del = 7000 + idx * 30
        bcg = 6800 + idx * 25
        fp_male = 100 + idx * 2
        c_sec = 22.0
        hepb = 88.0

        row_data = [
            d_name,
            anc_reg,
            anc_trim,
            inst_del,
            bcg,
            fp_male,
            anc,
            inst,
            immun,
            c_sec,
            hepb,
        ]

        for col_idx, val in enumerate(row_data):
            if val is not None:
                worksheet.write(row_idx, col_idx, val)
            else:
                worksheet.write_blank(row_idx, col_idx, "")
        row_idx += 1

    # Write a Total row at the end
    worksheet.write(row_idx, 0, "Maharashtra Total")
    for col_idx in range(1, len(headers)):
        worksheet.write(row_idx, col_idx, 99999) # Ignored value

    workbook.close()
    logger.info(f"Sample Excel sheet generated successfully at: {dest_path}")


if __name__ == "__main__":
    main()
