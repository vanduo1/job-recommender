# rec_service/schemas/recommendation.py

from pydantic import BaseModel, Field
from typing import List

# --- INPUT ---

class RecommendationRequest(BaseModel):
    """
    Schema cho "đầu vào" khi Hệ thống chính yêu cầu gợi ý.
    """
    user_id: str = Field(..., description="ID của ứng viên để cá nhân hóa")
   
    
    exclude_ids: List[str] = Field(
        default_factory=list, 
        description="Danh sách các job_posting_id cần loại bỏ"
    )
    
    limit: int = Field(default=10, gt=0, le=100)
    
# --- OUTPUT ---

class Recommendation(BaseModel):
    """
    Schema cho MỘT công việc được gợi ý.
    """
    job_id: str = Field(..., description="ID của công việc được gợi ý")
    score: float = Field(..., description="Điểm tương đồng (0 đến 1)")

class RecommendationResponse(BaseModel):
    """
    Schema cho "đầu ra" (response) chứa danh sách các gợi ý.
    """
    recommendations: List[Recommendation]
    
    class Config:
        schema_extra = {
            "example": {
                "recommendations": [
                    {"job_id": "job_abc_123", "score": 0.891},
                    {"job_id": "job_def_456", "score": 0.754}
                ]
            }
        }

class CompanyRecommendation(BaseModel):
    company_id:  str = Field(..., description="ID của công việc được gợi ý")
    company_name: str
    address: str | None = None
    website: str | None = None
    score: float          # Tổng điểm phù hợp
    match_job_count: int  # Số lượng job phù hợp tìm thấy (VD: "Hợp với 3 job")

class CompanyRecommendationResponse(BaseModel):
    recommendations: List[CompanyRecommendation]

class SimilarJobsRequest(BaseModel):
    job_id: str
    limit: int = 6