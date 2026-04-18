from fastapi import Depends, Request
from sqlalchemy.orm import Session
from app.core.db import get_db
from app.services.recommendation_engine import RecommendationEngine

def get_engine(request: Request) -> RecommendationEngine:
    """Lấy engine đã được tải ở lifespan."""
    return request.app.state.engine

# Export các dependencies đã sẵn sàng để "tiêm"
InjectSession = Depends(get_db)
InjectEngine = Depends(get_engine)