import json
import os
import math

def point_line_distance(point, start, end):
    if start == end:
        return math.sqrt((point[0] - start[0])**2 + (point[1] - start[1])**2)
    n = abs((end[0] - start[0]) * (start[1] - point[1]) - (start[0] - point[0]) * (end[1] - start[1]))
    d = math.sqrt((end[0] - start[0])**2 + (end[1] - start[1])**2)
    return n / d

def douglas_peucker(points, epsilon):
    if len(points) < 3:
        return points
    
    dmax = 0.0
    index = 0
    end = len(points) - 1
    for i in range(1, end):
        d = point_line_distance(points[i], points[0], points[end])
        if d > dmax:
            index = i
            dmax = d
            
    if dmax > epsilon:
        results1 = douglas_peucker(points[:index+1], epsilon)
        results2 = douglas_peucker(points[index:], epsilon)
        return results1[:-1] + results2
    else:
        return [points[0], points[end]]

def count_vertices(geom):
    gtype = geom.get("type")
    coords = geom.get("coordinates")
    if not coords:
        return 0
    if gtype == "Polygon":
        return sum(len(ring) for ring in coords)
    elif gtype == "MultiPolygon":
        return sum(sum(len(ring) for ring in poly) for poly in coords)
    return 0

def simplify_geometry(geom, epsilon, precision=4):
    gtype = geom.get("type")
    coords = geom.get("coordinates")
    if not coords:
        return geom
        
    if gtype == "Polygon":
        new_coords = []
        for ring in coords:
            simplified = douglas_peucker(ring, epsilon)
            rounded = [[round(p[0], precision), round(p[1], precision)] for p in simplified]
            new_coords.append(rounded)
        geom["coordinates"] = new_coords
    elif gtype == "MultiPolygon":
        new_coords = []
        for polygon in coords:
            new_polygon = []
            for ring in polygon:
                simplified = douglas_peucker(ring, epsilon)
                rounded = [[round(p[0], precision), round(p[1], precision)] for p in simplified]
                new_polygon.append(rounded)
            new_polygon.append(new_polygon) # wait, bug check: new_polygon.append(ring) is expected
            # wait, let's fix the nested list construction for MultiPolygon:
            # coords for MultiPolygon is: list of polygons, each polygon is list of rings, each ring is list of points.
            # So:
            # new_coords.append(new_polygon)
            # new_polygon is list of simplified rings.
            # Yes! Let's write it correctly.
    return geom

# Corrected simplify_geometry function
def simplify_geometry_correct(geom, epsilon, precision=4):
    gtype = geom.get("type")
    coords = geom.get("coordinates")
    if not coords:
        return geom
        
    if gtype == "Polygon":
        new_coords = []
        for ring in coords:
            simplified = douglas_peucker(ring, epsilon)
            rounded = [[round(p[0], precision), round(p[1], precision)] for p in simplified]
            new_coords.append(rounded)
        geom["coordinates"] = new_coords
    elif gtype == "MultiPolygon":
        new_coords = []
        for polygon in coords:
            new_polygon = []
            for ring in polygon:
                simplified = douglas_peucker(ring, epsilon)
                rounded = [[round(p[0], precision), round(p[1], precision)] for p in simplified]
                new_polygon.append(rounded)
            new_coords.append(new_polygon)
        geom["coordinates"] = new_coords
    return geom

def main():
    input_path = "C:/public_health_platform/india_district.geojson"
    print(f"Loading original GeoJSON from: {input_path}")
    
    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    # Filter for Maharashtra
    mh_features_original = [
        feat for feat in data.get("features", [])
        if feat.get("properties", {}).get("NAME_1") == "Maharashtra"
    ]
    
    print(f"Original Maharashtra features: {len(mh_features_original)}")
    original_vertices = sum(count_vertices(f["geometry"]) for f in mh_features_original)
    print(f"Original Maharashtra total vertices: {original_vertices}")
    
    epsilons = [0.0005, 0.001, 0.002, 0.005]
    
    for eps in epsilons:
        # Create a deep copy of features to avoid cumulative simplification
        import copy
        features_copy = copy.deepcopy(mh_features_original)
        
        for feat in features_copy:
            feat["geometry"] = simplify_geometry_correct(feat["geometry"], eps, 4)
            
        out_data = {
            "type": "FeatureCollection",
            "features": features_copy
        }
        
        output_filename = f"india_district_opt_{eps}.geojson"
        output_path = f"C:/public_health_platform/scripts/{output_filename}"
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(out_data, f)
            
        size_kb = os.path.getsize(output_path) / 1024
        opt_vertices = sum(count_vertices(feat["geometry"]) for feat in features_copy)
        reduction = (1 - (opt_vertices / original_vertices)) * 100
        
        print(f"Epsilon {eps:0.4f}: Size = {size_kb:.2f} KB | Vertices = {opt_vertices} | Reduction = {reduction:.2f}%")
        
        # Save epsilon 0.001 as the final selected optimized file in the root
        if eps == 0.001:
            chosen_path = "C:/public_health_platform/maharashtra_districts_optimized.geojson"
            with open(chosen_path, "w", encoding="utf-8") as f_chosen:
                json.dump(out_data, f_chosen)
            print(f"--> Saved selected epsilon {eps} to {chosen_path} ({os.path.getsize(chosen_path)/1024:.2f} KB)")

if __name__ == "__main__":
    main()
