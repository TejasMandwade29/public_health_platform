import os
import urllib.request
import json
import csv

DOWNLOAD_DIR = "raw_downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# 6 datasets, 3 candidates each
candidates = {
    "HMIS": [
        "https://hmis.mohfw.gov.in/download/hmis-data.csv",
        "https://raw.githubusercontent.com/datameet/hmis/master/data/hmis.csv",
        "https://raw.githubusercontent.com/cprindia/hmis/main/data.csv"
    ],
    "RHS": [
        "https://main.mohfw.gov.in/sites/default/files/RHS%202022-23.pdf",
        "https://raw.githubusercontent.com/datameet/rhs/master/rhs.csv",
        "https://raw.githubusercontent.com/dataful/rhs/main/rhs.csv"
    ],
    "GeoJSON": [
        "https://raw.githubusercontent.com/datameet/maps/master/Districts/Census_2011/2011_Dist.geojson",
        "https://raw.githubusercontent.com/yashveeeeeer/india-geodata/main/state/maharashtra.geojson",
        "https://raw.githubusercontent.com/HindustanTimesLabs/shapefiles/master/state_ut/maharashtra/district.geojson"
    ],
    "LGD": [
        "https://raw.githubusercontent.com/planemad/india-local-government-directory/master/administrative/2-district.csv",
        "https://raw.githubusercontent.com/ramSeraph/opendata/master/lgd/districts.csv",
        "https://lgdirectory.gov.in/downloadDirectory.do"
    ],
    "Population_Projections": [
        "https://main.mohfw.gov.in/sites/default/files/Population%20Projection%20Report%202011-2036%20-%20upload_compressed_0.pdf",
        "https://raw.githubusercontent.com/SaiSiddhardhaKalla/NFHS/main/population.csv",
        "https://raw.githubusercontent.com/datameet/population/master/projections.csv"
    ],
    "Census": [
        "https://raw.githubusercontent.com/AnkurDey76/India-Cencus-2011-Data-Analysis-Project/master/India_Census_2011.csv",
        "https://raw.githubusercontent.com/shashikant190/India-Census-2011-Dataset/main/india-census-2011.csv",
        "https://raw.githubusercontent.com/gggodhwani/indian_village_boundaries/master/csv/maharashtra.csv"
    ]
}

report = {}
req_headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

for dataset, urls in candidates.items():
    report[dataset] = []
    acquired = False
    
    for url in urls:
        candidate_result = {
            "url": url,
            "reachable": False,
            "downloaded": False,
            "error": None
        }
        
        if acquired:
            candidate_result["error"] = "Skipped (Already Acquired)"
            report[dataset].append(candidate_result)
            continue
            
        try:
            print(f"Checking {url}...")
            req = urllib.request.Request(url, headers=req_headers)
            with urllib.request.urlopen(req, timeout=10) as response:
                status_code = response.getcode()
                candidate_result["status_code"] = status_code
                
                if status_code == 200:
                    candidate_result["reachable"] = True
                    content_type = response.headers.get("Content-Type", "")
                    
                    if "text/html" in content_type and not url.endswith(".csv"):
                        candidate_result["error"] = f"HTML Response received, likely a portal/captcha. Content-Type: {content_type}"
                    else:
                        ext = "csv" if ".csv" in url else "json" if "json" in url else "pdf" if ".pdf" in url else "bin"
                        filename = f"{dataset}.{ext}"
                        filepath = os.path.join(DOWNLOAD_DIR, filename)
                        
                        with open(filepath, 'wb') as f:
                            f.write(response.read())
                                
                        candidate_result["downloaded"] = True
                        candidate_result["filename"] = filename
                        candidate_result["size"] = os.path.getsize(filepath)
                        candidate_result["format"] = ext
                        
                        # Analyze if it's CSV or JSON
                        if ext == "csv":
                            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                                reader = csv.DictReader(f)
                                rows = list(reader)
                                candidate_result["row_count"] = len(rows)
                                candidate_result["columns"] = reader.fieldnames if reader.fieldnames else []
                                
                                districts = set()
                                for row in rows:
                                    for k, v in row.items():
                                        if k and "district" in k.lower():
                                            districts.add(v)
                                candidate_result["district_count"] = len(districts)
                                candidate_result["maharashtra_coverage"] = "Maharashtra" in str(rows) or "27" in str(rows)
                                
                        elif ext == "json":
                            with open(filepath, "r", encoding="utf-8") as f:
                                try:
                                    data = json.load(f)
                                    features = data.get("features", [])
                                    candidate_result["row_count"] = len(features)
                                    if features:
                                        candidate_result["columns"] = list(features[0].get("properties", {}).keys())
                                    districts = set()
                                    for feat in features:
                                        props = feat.get("properties", {})
                                        for k, v in props.items():
                                            if "dist" in k.lower() or "dt" in k.lower():
                                                districts.add(v)
                                    candidate_result["district_count"] = len(districts)
                                    candidate_result["maharashtra_coverage"] = "Maharashtra" in str(data)[:1000]
                                except Exception as e:
                                    candidate_result["error"] = f"JSON Parse Error: {e}"
                                    
                        acquired = True
                else:
                    candidate_result["error"] = f"HTTP {status_code}"
                    
        except Exception as e:
            candidate_result["error"] = str(e)
            
        report[dataset].append(candidate_result)

with open("scripts/acquisition_results.json", "w") as f:
    json.dump(report, f, indent=2)

print("Done.")
