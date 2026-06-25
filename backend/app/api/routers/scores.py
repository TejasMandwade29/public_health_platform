import time
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.dependencies.db import get_db
from app.schemas.scores import ScoreResponse
from app.services.dashboard import get_leaderboard_scores
from app.core.logging import logger

router = APIRouter()


@router.get("/scores", response_model=List[ScoreResponse])
def get_scores(
    response: Response,
    year: Optional[int] = Query(None, description="Filter by reporting year"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: Optional[int] = Query(None, ge=1, description="Number of records to return"),
    db: Session = Depends(get_db)
):
    """
    Retrieve district scores for the leaderboard, sorted by composite_rank ascending.
    """
    start_time = time.perf_counter()
    
    results = get_leaderboard_scores(db, year=year, skip=skip, limit=limit)
    
    duration = time.perf_counter() - start_time
    # Set custom header to verify response time as requested
    response.headers["X-Response-Time-Ms"] = f"{duration * 1000.0:.2f}"
    
    logger.info(f"Retrieved {len(results)} scores in {duration * 1000.0:.2f}ms for year {year}")
    return results
