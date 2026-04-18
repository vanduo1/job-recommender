from pydantic import BaseModel, Field
from typing import Optional, List

class CandidateProfile(BaseModel):
    """
    Schema thông tin của một ứng viên
    dữ liệu đầu vào để tìm kiếm gợi ý
    """
    user_id: Optional[str] = Field(None, description="ID của ứng viên (nếu có)")
    skill: List[str] = Field(default_factory=list, description="Danh sách kỹ năng, ví dụ: ['Python', 'SQL']")
    work: Optional[str] = Field(None, description="Mô tả kinh nghiệm làm việc")
    certificate: Optional[str] = Field(None, description="Các chứng chỉ")
    location: Optional[str] = Field(None, description="Địa điểm mong muốn")
    experience: Optional[str] = Field(None, description="Mô tả kinh nghiệm, ví dụ: '5 năm kinh nghiệm'")
    career_objective: Optional[str] = Field(None, description="Mục tiêu nghề nghiệp")

    class Config:
        schema_extra = {
            "example": {
                "user_id": "u_123",
                "skill": ["Python", "FastAPI", "PostgreSQL", "Data Analysis"],
                "work": "Từng làm Senior Developer tại công ty X, xây dựng hệ thống ABC...",
                "certificate": "AWS Certified Solutions Architect",
                "location": "Ho Chi Minh City",
                "experience": "5 năm kinh nghiệm làm việc với Python",
                "career_objective": "Tìm kiếm vị trí Tech Lead để phát triển sản phẩm AI."
            }
        }
        