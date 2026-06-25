import pytest
from fastapi.testclient import TestClient
from fastapi import status


def test_get_scores_endpoint(db_client: TestClient) -> None:
    """Test retrieving scores with sorting, pagination, and year filtering."""
    # 1. Fetch scores without query params (should return all 36 districts)
    response = db_client.get("/api/v1/scores")
    assert response.status_code == status.HTTP_200_OK
    assert "X-Response-Time-Ms" in response.headers
    data = response.json()
    assert len(data) == 36

    # Verify sorting by composite_rank ascending
    ranks = [item["composite_rank"] for item in data if item["composite_rank"] is not None]
    assert ranks == sorted(ranks)

    # 2. Fetch with pagination
    response = db_client.get("/api/v1/scores?limit=10&skip=5")
    assert response.status_code == status.HTTP_200_OK
    paged_data = response.json()
    assert len(paged_data) == 10
    # Verify that the offset is correct (the first item rank should be greater than first of full list)
    assert paged_data[0]["district_name"] == data[5]["district_name"]

    # 3. Fetch with year filter
    response = db_client.get("/api/v1/scores?year=2023")
    assert response.status_code == status.HTTP_200_OK
    year_data = response.json()
    assert len(year_data) == 36

    # 4. Fetch with non-existent year
    response = db_client.get("/api/v1/scores?year=2099")
    assert response.status_code == status.HTTP_200_OK
    assert len(response.json()) == 0


def test_get_district_profile_endpoint(db_client: TestClient) -> None:
    """Test retrieving district profile by canonical ID and invalid ID handling."""
    # 1. Find a valid district from scores first
    scores_res = db_client.get("/api/v1/scores")
    assert scores_res.status_code == status.HTTP_200_OK
    scores = scores_res.json()
    valid_id = scores[0]["district_id"]
    valid_name = scores[0]["district_name"]

    # Retrieve profile
    response = db_client.get(f"/api/v1/districts/{valid_id}")
    assert response.status_code == status.HTTP_200_OK
    profile = response.json()
    
    # Check fields
    assert profile["district_id"] == valid_id
    assert profile["district_name"] == valid_name
    assert "district_code" in profile
    assert "state_name" in profile
    assert "population" in profile
    assert "area_sq_km" in profile
    assert "service_delivery_index" in profile
    assert "infrastructure_index" in profile
    assert "composite_score" in profile
    assert "composite_rank" in profile
    assert "component_scores" in profile
    assert "outlier_flags" in profile
    assert "confidence_score" in profile
    assert "methodology_version" in profile

    # 2. Retrieve profile with invalid ID (should return 404)
    response = db_client.get("/api/v1/districts/9999")
    assert response.status_code == status.HTTP_404_NOT_FOUND

    # 3. Retrieve profile with string ID on integer endpoint (should return 422 validation error)
    response = db_client.get(f"/api/v1/districts/{valid_name}")
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    # 4. Retrieve profile using the dedicated by-name endpoint
    response = db_client.get(f"/api/v1/districts/name/{valid_name}")
    assert response.status_code == status.HTTP_200_OK
    name_profile = response.json()
    assert name_profile["district_id"] == valid_id
    assert name_profile["district_name"] == valid_name

    # 5. Retrieve profile using alias on dedicated by-name endpoint (e.g. Ahmednagar -> Ahilyanagar)
    response = db_client.get("/api/v1/districts/name/Ahmednagar")
    assert response.status_code == status.HTTP_200_OK
    alias_profile = response.json()
    assert alias_profile["district_name"] == "Ahilyanagar"

    # 6. Retrieve profile with nonexistent name on dedicated by-name endpoint (should return 404)
    response = db_client.get("/api/v1/districts/name/NonexistentDistrictName")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_geojson_endpoint(db_client: TestClient) -> None:
    """Test retrieving score-enriched GeoJSON Features for Maharashtra."""
    response = db_client.get("/api/v1/geojson")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    # Verify valid FeatureCollection
    assert data["type"] == "FeatureCollection"
    features = data["features"]
    
    # Verify exactly 34 polygons/features returned
    assert len(features) == 34
    
    # Verify aggregated and normal properties
    thane_feature = None
    bombay_feature = None
    ahilya_feature = None
    
    for feat in features:
        props = feat["properties"]
        name = props.get("NAME_2")
        # Ensure required score fields exist
        assert "composite_score" in props
        assert "infrastructure_index" in props
        assert "service_delivery_index" in props
        assert "composite_rank" in props
        
        if name == "Thane":
            thane_feature = feat
        elif name == "Greater Bombay":
            bombay_feature = feat
        elif name == "Ahilyanagar":
            ahilya_feature = feat

    assert thane_feature is not None, "Thane polygon not found"
    assert bombay_feature is not None, "Greater Bombay polygon not found"
    assert ahilya_feature is not None, "Ahilyanagar polygon not found (alias mapping check failed)"


def test_get_outliers_endpoint(db_client: TestClient) -> None:
    """Test retrieving outliers with filtered fields and verifying counts."""
    response = db_client.get("/api/v1/outliers")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    # Verify exactly 6 outliers are returned (pre-seeded database count)
    assert len(data) == 6
    
    # Verify the specific response fields
    first_outlier = data[0]
    expected_fields = {
        "district_id",
        "district_name",
        "outlier_type",
        "severity",
        "explanation",
        "index_value",
        "confidence_score"
    }
    
    assert set(first_outlier.keys()) == expected_fields
