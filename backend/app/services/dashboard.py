import json
import os
import copy
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.models.district import District
from app.models.district_score import DistrictScore
from app.models.outlier_flag import OutlierFlag
from app.schemas.scores import ScoreResponse, DistrictProfileResponse, OutlierProfileResponse
from app.schemas.outliers import OutlierEnhancedResponse
from etl.normalizers import DistrictNormalizer

# In-memory cache for parsed Maharashtra GeoJSON features
MAHARASHTRA_FEATURES: Optional[List[Dict[str, Any]]] = None

def load_maharashtra_geojson() -> List[Dict[str, Any]]:
    """
    Load india_district.geojson, filter for Maharashtra districts, and cache features.
    """
    global MAHARASHTRA_FEATURES
    if MAHARASHTRA_FEATURES is not None:
        return MAHARASHTRA_FEATURES

    # Try container path first, then resolve relative to this file
    paths_to_try = [
        "/app/maharashtra_districts_optimized.geojson",
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "maharashtra_districts_optimized.geojson")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "maharashtra_districts_optimized.geojson")),
    ]
    
    geojson_path = None
    for p in paths_to_try:
        if os.path.exists(p):
            geojson_path = p
            break
            
    if not geojson_path:
        raise FileNotFoundError(
            f"GeoJSON file not found in any of the search locations: {paths_to_try}"
        )
        
    with open(geojson_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    features = [
        feat for feat in data.get("features", [])
        if feat.get("properties", {}).get("NAME_1") == "Maharashtra"
    ]
    
    MAHARASHTRA_FEATURES = features
    return MAHARASHTRA_FEATURES


def get_leaderboard_scores(
    db: Session,
    year: Optional[int] = None,
    skip: int = 0,
    limit: Optional[int] = None
) -> List[ScoreResponse]:
    """
    Retrieve district scores sorted by composite_rank ascending.
    Supports year filtering and pagination.
    """
    query = db.query(
        DistrictScore.district_id,
        District.district_name,
        DistrictScore.service_delivery_index,
        DistrictScore.infrastructure_index,
        DistrictScore.composite_score,
        DistrictScore.service_delivery_rank,
        DistrictScore.infrastructure_rank,
        DistrictScore.composite_rank,
        DistrictScore.confidence_score
    ).join(District, DistrictScore.district_id == District.id)

    if year is not None:
        query = query.filter(DistrictScore.year == year)
        
    query = query.order_by(DistrictScore.composite_rank.asc())

    if skip > 0:
        query = query.offset(skip)
    if limit is not None:
        query = query.limit(limit)

    results = query.all()

    return [
        ScoreResponse(
            district_id=row.district_id,
            district_name=row.district_name,
            service_delivery_index=row.service_delivery_index,
            infrastructure_index=row.infrastructure_index,
            composite_score=row.composite_score,
            service_delivery_rank=row.service_delivery_rank,
            infrastructure_rank=row.infrastructure_rank,
            composite_rank=row.composite_rank,
            confidence_score=row.confidence_score
        )
        for row in results
    ]


def get_district_profile(
    db: Session,
    district_id: int,
    year: Optional[int] = None
) -> Optional[DistrictProfileResponse]:
    """
    Retrieve complete district metadata, scores, and outlier flags for a district.
    """
    district = db.query(District).filter(District.id == district_id).first()
    if not district:
        return None

    score_query = db.query(DistrictScore).filter(DistrictScore.district_id == district_id)
    if year is not None:
        score_query = score_query.filter(DistrictScore.year == year)
    else:
        score_query = score_query.order_by(DistrictScore.year.desc())
        
    score = score_query.first()
    if not score:
        # If district exists but no score records are generated, return metadata with empty scores
        # or we can handle it via the schema defaults
        return DistrictProfileResponse(
            district_id=district.id,
            district_name=district.district_name,
            district_code=district.district_code,
            state_name=district.state_name,
            population=district.population,
            area_sq_km=district.area_sq_km,
            methodology_version="v1.0"
        )

    # Fetch outliers for this district in the matching year
    outliers = db.query(OutlierFlag).filter(
        OutlierFlag.district_id == district_id,
        OutlierFlag.year == score.year
    ).all()

    outlier_list = [
        OutlierProfileResponse(
            outlier_type=o.outlier_type,
            severity=o.severity,
            explanation=o.explanation,
            index_value=o.index_value,
            confidence_score=o.confidence_score
        )
        for o in outliers
    ]

    return DistrictProfileResponse(
        district_id=district.id,
        district_name=district.district_name,
        district_code=district.district_code,
        state_name=district.state_name,
        population=district.population,
        area_sq_km=district.area_sq_km,
        service_delivery_index=score.service_delivery_index,
        infrastructure_index=score.infrastructure_index,
        composite_score=score.composite_score,
        composite_rank=score.composite_rank,
        service_delivery_rank=score.service_delivery_rank,
        infrastructure_rank=score.infrastructure_rank,
        component_scores=score.component_scores,
        outlier_flags=outlier_list,
        confidence_score=score.confidence_score,
        methodology_version=score.methodology_version
    )


def get_district_profile_by_name(
    db: Session,
    name: str,
    year: Optional[int] = None
) -> Optional[DistrictProfileResponse]:
    """
    Retrieve complete district metadata, scores, and outlier flags for a district by name/alias.
    """
    normalizer = DistrictNormalizer()
    norm_res = normalizer.normalize(name)
    if not norm_res.matched or not norm_res.canonical:
        return None

    district = db.query(District).filter(District.district_name == norm_res.canonical).first()
    if not district:
        return None

    return get_district_profile(db, district_id=district.id, year=year)


def get_geojson_collection(
    db: Session,
    year: int = 2023
) -> Dict[str, Any]:
    """
    Filter india_district.geojson for Maharashtra, apply aliasing, aggregate split-districts,
    and attach scores to each feature.
    """
    # 1. Load baseline Maharashtra features
    base_features = copy.deepcopy(load_maharashtra_geojson())

    # 2. Fetch all scores for the specified year
    db_scores = db.query(DistrictScore, District.district_name).join(
        District, DistrictScore.district_id == District.id
    ).filter(DistrictScore.year == year).all()

    score_map = {name: s for s, name in db_scores}

    # 3. Aliasing rules
    ALIAS_MAP = {
        "Ahmednagar": "Ahilyanagar",
        "Aurangabad": "Chhatrapati Sambhajinagar",
        "Osmanabad": "Dharashiv",
        "Bid": "Beed",
        "Buldana": "Buldhana",
        "Garhchiroli": "Gadchiroli",
        "Gondiya": "Gondia",
        "Raigarh": "Raigad"
    }

    # 4. Map & Aggregate properties
    for feat in base_features:
        props = feat["properties"]
        raw_name = props.get("NAME_2", "")
        
        # Apply alias mapping if any
        mapped_name = ALIAS_MAP.get(raw_name, raw_name)
        props["NAME_2"] = mapped_name

        # Temporary aggregations
        if mapped_name == "Thane":
            # Thane polygon score = average(Thane, Palghar)
            s_thane = score_map.get("Thane")
            s_palghar = score_map.get("Palghar")
            if s_thane and s_palghar:
                props["composite_score"] = (s_thane.composite_score + s_palghar.composite_score) / 2.0
                props["infrastructure_index"] = (s_thane.infrastructure_index + s_palghar.infrastructure_index) / 2.0
                props["service_delivery_index"] = (s_thane.service_delivery_index + s_palghar.service_delivery_index) / 2.0
                props["composite_rank"] = (s_thane.composite_rank + s_palghar.composite_rank) / 2.0
            elif s_thane:
                props["composite_score"] = s_thane.composite_score
                props["infrastructure_index"] = s_thane.infrastructure_index
                props["service_delivery_index"] = s_thane.service_delivery_index
                props["composite_rank"] = s_thane.composite_rank
            else:
                props["composite_score"] = None
                props["infrastructure_index"] = None
                props["service_delivery_index"] = None
                props["composite_rank"] = None

        elif mapped_name == "Greater Bombay":
            # Greater Bombay polygon score = average(Mumbai City, Mumbai Suburban)
            s_city = score_map.get("Mumbai City")
            s_sub = score_map.get("Mumbai Suburban")
            if s_city and s_sub:
                props["composite_score"] = (s_city.composite_score + s_sub.composite_score) / 2.0
                props["infrastructure_index"] = (s_city.infrastructure_index + s_sub.infrastructure_index) / 2.0
                props["service_delivery_index"] = (s_city.service_delivery_index + s_sub.service_delivery_index) / 2.0
                props["composite_rank"] = (s_city.composite_rank + s_sub.composite_rank) / 2.0
            elif s_city:
                props["composite_score"] = s_city.composite_score
                props["infrastructure_index"] = s_city.infrastructure_index
                props["service_delivery_index"] = s_city.service_delivery_index
                props["composite_rank"] = s_city.composite_rank
            else:
                props["composite_score"] = None
                props["infrastructure_index"] = None
                props["service_delivery_index"] = None
                props["composite_rank"] = None

        else:
            # Direct mapping
            s_dist = score_map.get(mapped_name)
            if s_dist:
                props["composite_score"] = s_dist.composite_score
                props["infrastructure_index"] = s_dist.infrastructure_index
                props["service_delivery_index"] = s_dist.service_delivery_index
                props["composite_rank"] = s_dist.composite_rank
            else:
                props["composite_score"] = None
                props["infrastructure_index"] = None
                props["service_delivery_index"] = None
                props["composite_rank"] = None

    return {
        "type": "FeatureCollection",
        "features": base_features
    }


def get_outliers_list(
    db: Session,
    year: Optional[int] = None,
    outlier_type: Optional[str] = None,
    severity: Optional[str] = None,
    triggering_index: Optional[str] = None
) -> List[OutlierEnhancedResponse]:
    """
    Retrieve list of outliers with district names, matching the enhanced schema requirements.
    """
    query = db.query(OutlierFlag, District.district_name).join(
        District, OutlierFlag.district_id == District.id
    )

    if year is not None:
        query = query.filter(OutlierFlag.year == year)
    if outlier_type is not None:
        query = query.filter(OutlierFlag.outlier_type == outlier_type)
    if severity is not None:
        query = query.filter(OutlierFlag.severity == severity)
    if triggering_index is not None:
        query = query.filter(OutlierFlag.triggering_index == triggering_index)

    results = query.all()

    return [
        OutlierEnhancedResponse(
            district_id=flag.district_id,
            district_name=district_name,
            outlier_type=flag.outlier_type,
            severity=flag.severity,
            explanation=flag.explanation,
            index_value=flag.index_value,
            confidence_score=flag.confidence_score
        )
        for flag, district_name in results
    ]
