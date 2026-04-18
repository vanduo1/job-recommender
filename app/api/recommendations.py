from fastapi import APIRouter, Body, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import Any
from app.schemas.recommendation import (
    CompanyRecommendationResponse,
    RecommendationRequest, 
    RecommendationResponse,
    SimilarJobsRequest
)
from app.services.recommendation_engine import RecommendationEngine
from app.api.dependencies import InjectSession, InjectEngine # Import dependencies

router = APIRouter()

@router.post("/", response_model=RecommendationResponse, summary="Lấy danh sách gợi ý việc làm (Hybrid)")
async def get_recommendations(
    request: RecommendationRequest = Body(...),
    db: Session = InjectSession,
    engine: RecommendationEngine = InjectEngine
) -> Any:
    """
    Endpoint chính (Đã nâng cấp Hybrid):
    Chỉ nhận 'user_id' và tự lắp ráp hồ sơ
    từ các bảng CSDL bản sao
    và trả về
    danh sách các job_id (job_posting_id) tương đồng nhất.
    """
    try:
        recommendations = engine.get_recommendations(
            db=db,
            user_id=request.user_id,
            exclude_ids=request.exclude_ids,
            limit=request.limit
        )
        return RecommendationResponse(recommendations=recommendations)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi máy chủ nội bộ: {str(e)}")

@router.post("/companies", response_model=CompanyRecommendationResponse, summary="Gợi ý Doanh nghiệp phù hợp")
async def recommend_companies(
    request: RecommendationRequest = Body(...),
    db: Session = InjectSession,
    engine: RecommendationEngine = InjectEngine
) -> Any:
    """
    Gợi ý các công ty phù hợp dựa trên việc tổng hợp các công việc (Jobs) 
    mà AI cho rằng ứng viên sẽ thích.
    """
    try:
        results = engine.get_company_recommendations(
            db=db,
            user_id=request.user_id,
            limit=request.limit
        )
        return {"recommendations": results}
        
    except Exception as e:
        # In lỗi ra terminal để debug dễ hơn
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Lỗi Server: {str(e)}")
    
@router.post("/similar-jobs", response_model=RecommendationResponse, summary="Gợi ý việc làm tương tự")
async def get_similar_jobs(
    request: SimilarJobsRequest = Body(...),
    db: Session = InjectSession,
    engine: RecommendationEngine = InjectEngine
) -> Any:
    try:
        results = engine.get_similar_jobs(
            db=db,
            job_id=request.job_id,
            limit=request.limit
        )
        return {"recommendations": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi Server: {str(e)}")