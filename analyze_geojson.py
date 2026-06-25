import os
import json

file_path = "C:/public_health_platform/india_district.geojson"
size_bytes = os.path.getsize(file_path)

with open(file_path, "r", encoding="utf-8") as f:
    data = json.load(f)

geojson_type = data.get("type")
crs = data.get("crs")
features = data.get("features", [])
total_features = len(features)

states = set()
mh_districts_raw = []
mh_features = []

for feat in features:
    props = feat.get("properties", {})
    state_name = props.get("NAME_1", "")
    dist_name = props.get("NAME_2", "")
    if state_name:
        states.add(state_name)
    if state_name == "Maharashtra":
        mh_districts_raw.append(dist_name)
        mh_features.append(feat)

canonical = {
    "Ahilyanagar", "Akola", "Amravati", "Beed", "Bhandara", "Buldhana", "Chandrapur",
    "Chhatrapati Sambhajinagar", "Dharashiv", "Dhule", "Gadchiroli", "Gondia", "Hingoli",
    "Jalgaon", "Jalna", "Kolhapur", "Latur", "Mumbai City", "Mumbai Suburban", "Nagpur",
    "Nanded", "Nandurbar", "Nashik", "Palghar", "Parbhani", "Pune", "Raigad", "Ratnagiri",
    "Sangli", "Satara", "Sindhudurg", "Solapur", "Thane", "Wardha", "Washim", "Yavatmal"
}

exact_matches = []
extra_districts = []
alias_matches = []

# Simple matching logic
for d in mh_districts_raw:
    if d in canonical:
        exact_matches.append(d)
    else:
        extra_districts.append(d)

missing_districts = list(canonical - set(exact_matches))

# Geometry analysis
multipolygon_count = 0
polygon_count = 0
invalid_geom_count = 0 # simple fallback check

try:
    from shapely.geometry import shape
    has_shapely = True
except ImportError:
    has_shapely = False

for feat in mh_features:
    geom = feat.get("geometry", {})
    gtype = geom.get("type", "")
    if gtype == "MultiPolygon":
        multipolygon_count += 1
    elif gtype == "Polygon":
        polygon_count += 1
        
    if has_shapely:
        try:
            s = shape(geom)
            if not s.is_valid:
                invalid_geom_count += 1
        except Exception:
            invalid_geom_count += 1
    else:
        # fallback simple check
        coords = geom.get("coordinates")
        if not coords or len(coords) == 0:
            invalid_geom_count += 1

output = {
    "file_path": file_path,
    "size_mb": size_bytes / (1024 * 1024),
    "type": geojson_type,
    "crs": crs,
    "total_features": total_features,
    "unique_states": list(states),
    "mh_district_count": len(mh_districts_raw),
    "mh_districts": mh_districts_raw,
    "exact_matches": exact_matches,
    "extra_districts": extra_districts,
    "missing_districts": missing_districts,
    "geometry_stats": {
        "multipolygon_count": multipolygon_count,
        "polygon_count": polygon_count,
        "invalid_count": invalid_geom_count,
        "shapely_used": has_shapely
    }
}

print(json.dumps(output, indent=2))
