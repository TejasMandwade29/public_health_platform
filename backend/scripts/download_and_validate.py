import os
import urllib.request
import csv
import json

DOWNLOAD_DIR = "raw_downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

urls = {
    "NFHS-5": "https://raw.githubusercontent.com/pratapvardhan/NFHS-5/master/data/factsheets/maharashtra.csv",
    "LGD_Districts": "https://raw.githubusercontent.com/planemad/india-local-government-directory/master/data/districts.csv",
    "GeoJSON": "https://raw.githubusercontent.com/yashveeeeeer/india-geodata/master/state/maharashtra.geojson"
}

results = []

for name, url in urls.items():
    print(f"Downloading {name}...")
    file_path = os.path.join(DOWNLOAD_DIR, f"{name}_{url.split('.')[-1]}")
    try:
        urllib.request.urlretrieve(url, file_path)
        size = os.path.getsize(file_path)
        
        if "csv" in url:
            with open(file_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                num_rows = len(rows)
                cols = reader.fieldnames
                districts = set()
                for row in rows:
                    if "District" in row:
                        districts.add(row["District"])
                    elif "districtName" in row:
                        districts.add(row["districtName"])
                    elif "name" in row:
                        districts.add(row["name"])
                
        elif "json" in url:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            num_rows = len(data.get("features", []))
            cols = list(data["features"][0]["properties"].keys()) if num_rows > 0 else []
            districts = set()
            for feat in data.get("features", []):
                districts.add(feat["properties"].get("dtname", feat["properties"].get("district")))
                
        results.append({
            "dataset": name,
            "status": "SUCCESS",
            "size_bytes": size,
            "rows": num_rows,
            "columns": len(cols),
            "district_count": len(districts)
        })
    except Exception as e:
        results.append({
            "dataset": name,
            "status": f"FAILED: {e}"
        })

print(json.dumps(results, indent=2))
