from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import Any

from app.schemas.admin import TrainStatusResponse
from app.services.recommendation_engine import RecommendationEngine
from app.api.dependencies import InjectSession, InjectEngine

router = APIRouter()

@router.post("/retrain", response_model=TrainStatusResponse, summary="Kích hoạt huấn luyện lại Content-Based")
async def trigger_retrain(
    db: Session = InjectSession,
    engine: RecommendationEngine = InjectEngine
) -> Any:
    try:
        # Gọi hàm train Content-Based
        train_stats = engine.train(db)
        
        if train_stats["status"] == "error":
            raise HTTPException(status_code=500, detail=f"Lỗi huấn luyện: {train_stats.get('message')}")
        
        return TrainStatusResponse(
            status=train_stats["status"],
            total_jobs=train_stats["total_jobs"],
            message=f"Huấn luyện Content-Based thành công. Đã vector hóa {train_stats['total_jobs']} jobs."
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi máy chủ nội bộ: {str(e)}")
    

@router.post(
    "/retrain-cf", 
    response_model=TrainStatusResponse, 
    summary="Kích hoạt huấn luyện lại Collaborative Filtering"
)
async def trigger_retrain_cf(
    db: Session = InjectSession,
    engine: RecommendationEngine = InjectEngine
) -> Any:
    print("API /admin/retrain-cf được gọi...")
    try:
        # Gọi hàm train Collaborative Filtering
        train_stats = engine.train_collaborative_filtering(db)
        
        if "error" in train_stats["status"]:
            raise HTTPException(status_code=500, detail=f"Lỗi huấn luyện CF: {train_stats.get('message')}")
            
        # Lấy thông tin thống kê để hiển thị ra message
        users_count = train_stats.get("users", 0)
        jobs_count = train_stats.get("jobs", 0)

        return TrainStatusResponse(
            status=train_stats["status"],
            message=f"Huấn luyện CF thành công. (Học từ {users_count} users và {jobs_count} jobs)",
            total_jobs=jobs_count 
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi máy chủ nội bộ: {str(e)}")