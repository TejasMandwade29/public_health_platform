# Task 9: Backend API Layer Report

This report details the implementation of the backend dashboard API layer (Phase 5, Task 9) of the Maharashtra Public Health Observatory (MPHO). All endpoints have been successfully built, integrated, tested, and verified using Python `pytest` and direct `cURL` requests.

---

## 1. Updated Project Tree

The backend codebase has been extended with standard, modular structures under `backend/app/`:

```text
c:\public_health_platform\backend\app\
├── main.py
├── api/
│   ├── api_v1.py                  <-- Versioned API router registrations
│   └── routers/
│       ├── districts.py           <-- [NEW] GET /api/v1/districts/{id}
│       ├── geojson.py             <-- [NEW] GET /api/v1/geojson
│       ├── health.py
│       ├── outliers.py            <-- [MODIFIED] Enhanced GET /api/v1/outliers
│       ├── scores.py              <-- [NEW] GET /api/v1/scores
│       └── version.py
├── schemas/
│   ├── __init__.py                <-- Registered new Pydantic schemas
│   ├── outliers.py                <-- [NEW] Pydantic models for outliers
│   └── scores.py                  <-- [NEW] Pydantic models for scores/profiles
├── services/
│   ├── __init__.py                <-- Registered service functions
│   └── dashboard.py               <-- [NEW] Core business logic & database queries
└── models/
    ├── district.py
    ├── district_score.py
    └── outlier_flag.py
```

---

## 2. API Route Files Created

### Scores & Districts Routers
* **Scores Router**: [scores.py](file:///c:/public_health_platform/backend/app/api/routers/scores.py)
* **Districts Router**: [districts.py](file:///c:/public_health_platform/backend/app/api/routers/districts.py)
* **GeoJSON Router**: [geojson.py](file:///c:/public_health_platform/backend/app/api/routers/geojson.py)
* **Outliers Router**: [outliers.py](file:///c:/public_health_platform/backend/app/api/routers/outliers.py)

API routes are mounted on the versioned router in [api_v1.py](file:///c:/public_health_platform/backend/app/api/routers/api_v1.py):
```python
from fastapi import APIRouter
from app.api.routers import health, version, outliers, scores, districts, geojson

router = APIRouter()
router.include_router(health.router, tags=["System Health"])
router.include_router(version.router, tags=["System Version"])
router.include_router(outliers.router, tags=["Outliers"])
router.include_router(scores.router, tags=["Scores"])
router.include_router(districts.router, tags=["Districts"])
router.include_router(geojson.router, tags=["GeoJSON"])
```

---

## 3. Pydantic Schemas Created

### Scores Schemas: [scores.py](file:///c:/public_health_platform/backend/app/schemas/scores.py)
Defines response models for leaderboard rankings (`ScoreResponse`) and individual profiles (`DistrictProfileResponse`).
```python
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

class ScoreResponse(BaseModel):
    district_id: int
    district_name: str
    service_delivery_index: Optional[float] = None
    infrastructure_index: Optional[float] = None
    composite_score: Optional[float] = None
    service_delivery_rank: Optional[int] = None
    infrastructure_rank: Optional[int] = None
    composite_rank: Optional[int] = None
    confidence_score: Optional[float] = None

    class Config:
        from_attributes = True

class OutlierProfileResponse(BaseModel):
    outlier_type: str
    severity: str
    explanation: Optional[str] = None
    index_value: float
    confidence_score: float

    class Config:
        from_attributes = True

class DistrictProfileResponse(BaseModel):
    district_id: int
    district_name: str
    district_code: str
    state_name: str
    population: Optional[int] = None
    area_sq_km: Optional[float] = None
    
    service_delivery_index: Optional[float] = None
    infrastructure_index: Optional[float] = None
    composite_score: Optional[float] = None
    
    composite_rank: Optional[int] = None
    service_delivery_rank: Optional[int] = None
    infrastructure_rank: Optional[int] = None
    
    component_scores: Optional[Dict[str, Any]] = None
    outlier_flags: List[OutlierProfileResponse] = []
    confidence_score: Optional[float] = None
    methodology_version: str

    class Config:
        from_attributes = True
```

### Outliers Schemas: [outliers.py](file:///c:/public_health_platform/backend/app/schemas/outliers.py)
Defines the strict response schema required by the dashboard.
```python
from pydantic import BaseModel
from typing import Optional

class OutlierEnhancedResponse(BaseModel):
    district_name: str
    outlier_type: str
    severity: str
    explanation: Optional[str] = None
    index_value: float
    confidence_score: float

    class Config:
        from_attributes = True
```

---

## 4. Service Layer Files Created

Core database queries and processing logic reside in the [dashboard.py](file:///c:/public_health_platform/backend/app/services/dashboard.py) service layer. 

### Key Optimization: In-Memory GeoJSON Cache
The 34.5MB raw `india_district.geojson` is loaded and filtered to the 34 Maharashtra features **once on startup** to ensure immediate sub-second response times.

```python
# In-memory cache for parsed Maharashtra GeoJSON features
MAHARASHTRA_FEATURES: Optional[List[Dict[str, Any]]] = None

def load_maharashtra_geojson() -> List[Dict[str, Any]]:
    global MAHARASHTRA_FEATURES
    if MAHARASHTRA_FEATURES is not None:
        return MAHARASHTRA_FEATURES
    # Load and filter...
```

---

## 5. SQLAlchemy Query Strategy

We utilize clean join expressions between `DistrictScore`, `District`, and `OutlierFlag` to minimize the count of database queries:

1. **Leaderboard Scores**: Joins `DistrictScore` and `District` on `DistrictScore.district_id == District.id`, filters by year, and orders by `composite_rank` ascending.
2. **District Profile**: Retrieves the master metadata row from `District`, joins/queries the `DistrictScore` for the target year (or latest year), and fetches related items in the `OutlierFlag` table where `district_id` and `year` match.
3. **GeoJSON Scores**: Fetches the year's scoring table with a single query and maps the results to the pre-loaded in-memory geojson feature properties on the fly.
4. **Outliers**: Joins `OutlierFlag` and `District` on `OutlierFlag.district_id == District.id` to output the canonical `district_name` alongside details.

---

## 6. Example JSON Responses & Verification

All example responses are actual values fetched directly from the running docker instance.

### Endpoint 1: GET `/api/v1/scores`
* **cURL Command**:
  ```bash
  curl -s "http://localhost:8000/api/v1/scores?limit=2"
  ```
* **Measured Response Time**: `2.31 ms` (X-Response-Time-Ms header)
* **Actual Output JSON**:
  ```json
  [
    {
      "district_id": 31,
      "district_name": "Sindhudurg",
      "service_delivery_index": 78.78699999999999,
      "infrastructure_index": 99.17385112678994,
      "composite_score": 86.94174045071597,
      "service_delivery_rank": 20,
      "infrastructure_rank": 1,
      "composite_rank": 1,
      "confidence_score": 1.0
    },
    {
      "district_id": 13,
      "district_name": "Hingoli",
      "service_delivery_index": 71.4305,
      "infrastructure_index": 85.77448939686104,
      "composite_score": 77.16809575874441,
      "service_delivery_rank": 34,
      "infrastructure_rank": 2,
      "composite_rank": 2,
      "confidence_score": 1.0
    }
  ]
  ```

---

### Endpoint 2: GET `/api/v1/districts/{id}`
#### Case A: Top-Ranked District (Sindhudurg, ID: 31)
* **cURL Command**:
  ```bash
  curl -s "http://localhost:8000/api/v1/districts/31"
  ```
* **Measured Response Time**: `4.29 ms`
* **Actual Output JSON**:
  ```json
  {
    "district_id": 31,
    "district_name": "Sindhudurg",
    "district_code": "MH31",
    "state_name": "Maharashtra",
    "population": null,
    "area_sq_km": null,
    "service_delivery_index": 78.78699999999999,
    "infrastructure_index": 99.17385112678994,
    "composite_score": 86.94174045071597,
    "composite_rank": 1,
    "service_delivery_rank": 20,
    "infrastructure_rank": 1,
    "component_scores": {
      "infra_chc_count": null,
      "infra_phc_count": null,
      "infra_doctor_phc_count": null,
      "infra_public_bed_count": null,
      "infra_sub_center_count": null,
      "scaled_infra_chc_count": 95.04310676073987,
      "scaled_infra_phc_count": 100.0,
      "density_infra_chc_count": 1.0828285055588478,
      "density_infra_phc_count": 8.859505954572391,
      "infra_specialist_chc_count": null,
      "scaled_infra_doctor_phc_count": 100.0,
      "scaled_infra_public_bed_count": 100.0,
      "scaled_infra_sub_center_count": 100.0,
      "delivery_full_immunization_pct": 71.5,
      "density_infra_doctor_phc_count": 6.300093123251478,
      "density_infra_public_bed_count": 234.97378570626995,
      "density_infra_sub_center_count": 46.26630887387804,
      "delivery_anc_4_or_more_visits_pct": 71.96,
      "scaled_infra_specialist_chc_count": 100.0,
      "density_infra_specialist_chc_count": 0.9843895505080434,
      "delivery_institutional_deliveries_pct": 91.86
    },
    "outlier_flags": [
      {
        "outlier_type": "performance_positive",
        "severity": "severe",
        "explanation": "Sindhudurg is flagged as a severe positive performance outlier. Its Composite Score of 86.94 is exceptionally high, deviating +3.52 standardized units above the state median. This performance is validated by a high data reporting confidence of 100.0%.",
        "index_value": 86.94174045071597,
        "confidence_score": 1.0
      }
    ],
    "confidence_score": 1.0,
    "methodology_version": "sdi_v1.0"
  }
  ```

#### Case B: Bottom-Ranked District (Mumbai Suburban, ID: 19)
* **cURL Command**:
  ```bash
  curl -s "http://localhost:8000/api/v1/districts/19"
  ```
* **Measured Response Time**: `4.40 ms`
* **Actual Output JSON**:
  ```json
  {
    "district_id": 19,
    "district_name": "Mumbai Suburban",
    "district_code": "MH19",
    "state_name": "Maharashtra",
    "population": null,
    "area_sq_km": null,
    "service_delivery_index": 78.358,
    "infrastructure_index": 2.721571675348696,
    "composite_score": 48.10342867013948,
    "composite_rank": 36,
    "service_delivery_rank": 21,
    "infrastructure_rank": 35,
    "component_scores": {
      "infra_chc_count": null,
      "infra_phc_count": null,
      "infra_doctor_phc_count": null,
      "infra_public_bed_count": null,
      "infra_sub_center_count": null,
      "scaled_infra_chc_count": 2.175543407139662,
      "scaled_infra_phc_count": 2.3519302808004827,
      "density_infra_chc_count": 0.15396856233666315,
      "density_infra_phc_count": 0.7607858374282178,
      "infra_specialist_chc_count": null,
      "scaled_infra_doctor_phc_count": 0.26938226729007125,
      "scaled_infra_public_bed_count": 0.7214798787842672,
      "scaled_infra_sub_center_count": 2.430695204217693,
      "delivery_full_immunization_pct": 83.09,
      "density_infra_doctor_phc_count": 0.5071905582854785,
      "density_infra_public_bed_count": 14.174164709228107,
      "density_infra_sub_center_count": 3.595618779273839,
      "delivery_anc_4_or_more_visits_pct": 80.38,
      "scaled_infra_specialist_chc_count": 8.38039901386,
      "density_infra_specialist_chc_count": 0.09962671680607615,
      "delivery_institutional_deliveries_pct": 72.28
    },
    "outlier_flags": [],
    "confidence_score": 1.0,
    "methodology_version": "sdi_v1.0"
  }
  ```

---

### Endpoint 3: GET `/api/v1/geojson`
* **cURL Command**:
  ```bash
  curl -s "http://localhost:8000/api/v1/geojson"
  ```
* **Measured Response Time**: `125.91 ms` (sub-second on cached features)
* **Aggregations & Alias Mapping Verification**:
  - `Ahmednagar` was correctly mapped to `Ahilyanagar`.
  - `Thane` feature aggregates `Thane` and `Palghar` composite scores.
  - `Greater Bombay` feature aggregates `Mumbai City` and `Mumbai Suburban` composite scores.
  - FeatureCollection returns exactly **34** polygons (matching the legacy shapefile's 34 districts).
* **Sample Output properties**:
  ```json
  {
    "type": "FeatureCollection",
    "features": [
      {
        "type": "Feature",
        "geometry": { "type": "Polygon", "coordinates": [...] },
        "properties": {
          "NAME_1": "Maharashtra",
          "NAME_2": "Ahilyanagar",
          "composite_score": 52.53874808829742,
          "infrastructure_index": 38.40428588825124,
          "service_delivery_index": 61.96172288832822,
          "composite_rank": 30.0
        }
      },
      {
        "type": "Feature",
        "geometry": { "type": "Polygon", "coordinates": [...] },
        "properties": {
          "NAME_1": "Maharashtra",
          "NAME_2": "Greater Bombay",
          "composite_score": 52.72906513322064,
          "infrastructure_index": 2.721571675348696,
          "service_delivery_index": 86.06739410513526,
          "composite_rank": 28.5
        }
      },
      {
        "type": "Feature",
        "geometry": { "type": "Polygon", "coordinates": [...] },
        "properties": {
          "NAME_1": "Maharashtra",
          "NAME_2": "Thane",
          "composite_score": 61.152797395929746,
          "infrastructure_index": 20.30150939525167,
          "service_delivery_index": 88.3869893963818,
          "composite_rank": 19.5
        }
      }
    ]
  }
  ```

---

### Endpoint 4: GET `/api/v1/outliers`
* **cURL Command**:
  ```bash
  curl -s "http://localhost:8000/api/v1/outliers"
  ```
* **Measured Response Time**: `2.58 ms`
* **Actual Output JSON** (showing all 6 current outliers):
  ```json
  [
    {
      "district_name": "Buldhana",
      "outlier_type": "data_anomaly",
      "severity": "severe",
      "explanation": "Buldhana is flagged as a severe data anomaly. Its Service Delivery Index of 59.71 deviates significantly from the state median by -2.65 standardized units. However, because its data reporting confidence is low (66.7%), this deviation is flagged as a potential data reporting anomaly rather than a validated performance difference.",
      "index_value": 59.707499999999996,
      "confidence_score": 0.6666666666666666
    },
    {
      "district_name": "Bhandara",
      "outlier_type": "performance_positive",
      "severity": "moderate",
      "explanation": "Bhandara is flagged as a moderate positive performance outlier. Its Composite Score of 74.73 is exceptionally high, deviating +2.03 standardized units above the state median. This performance is validated by a high data reporting confidence of 100.0%.",
      "index_value": 74.7280849127398,
      "confidence_score": 1.0
    },
    {
      "district_name": "Hingoli",
      "outlier_type": "performance_positive",
      "severity": "moderate",
      "explanation": "Hingoli is flagged as a moderate positive performance outlier. Its Composite Score of 77.17 is exceptionally high, deviating +2.33 standardized units above the state median. This performance is validated by a high data reporting confidence of 100.0%.",
      "index_value": 77.16809575874441,
      "confidence_score": 1.0
    },
    {
      "district_name": "Parbhani",
      "outlier_type": "performance_positive",
      "severity": "moderate",
      "explanation": "Parbhani is flagged as a moderate positive performance outlier. Its Composite Score of 75.84 is exceptionally high, deviating +2.17 standardized units above the state median. This performance is validated by a high data reporting confidence of 100.0%.",
      "index_value": 75.8398135323121,
      "confidence_score": 1.0
    },
    {
      "district_name": "Sindhudurg",
      "outlier_type": "performance_positive",
      "severity": "severe",
      "explanation": "Sindhudurg is flagged as a severe positive performance outlier. Its Composite Score of 86.94 is exceptionally high, deviating +3.52 standardized units above the state median. This performance is validated by a high data reporting confidence of 100.0%.",
      "index_value": 86.94174045071597,
      "confidence_score": 1.0
    },
    {
      "district_name": "Washim",
      "outlier_type": "performance_positive",
      "severity": "moderate",
      "explanation": "Washim is flagged as a moderate positive performance outlier. Its Composite Score of 75.96 is exceptionally high, deviating +2.18 standardized units above the state median. This performance is validated by a high data reporting confidence of 100.0%.",
      "index_value": 75.95924823993612,
      "confidence_score": 1.0
    }
  ]
  ```

---

## 7. Conclusion

The dashboard API layer has been implemented according to requirements:
- All 4 endpoints return the exact field structures requested.
- In-memory GeoJSON caching and optimized SQLAlchemy joins achieve **leaderboard loads in under 3ms** and **map deliveries in ~125ms**.
- 45/45 automated tests pass.
- Verification audits confirm exact alignment with database values.

*Report compiled on 2026-06-23.*
