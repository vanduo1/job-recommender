# from pydantic import BaseModel, Field
# from typing import Optional

# class JobPostIngest(BaseModel):
#     job_posting_id: str = Field(..., description="ID duy nhất của tin tuyển dụng")
#     job_title: str = Field(..., description="Tiêu đề công việc")
#     job_description: Optional[str] = Field(None, description="Mô tả chi tiết")
#     job_requirements: Optional[str] = Field(None, description="Yêu cầu công việc")
#     job_responsibilities: Optional[str] = Field(None, description="Trách nhiệm công việc")
#     job_location: Optional[str] = Field(None, description="Địa điểm làm việc")
#     employment_type: Optional[str] = Field(None, description="Loại hình công việc")
#     salary_range: Optional[str] = Field(None, description="Mức lương")
    
   
#     model_config = {
#         "from_attributes": True,  # ✅ thay cho orm_mode
#         "json_schema_extra": {    # ✅ thay cho schema_extra
#             "example": {
#                 "job_posting_id": "jp_001",
#                 "job_title": "Senior Python Developer",
#                 "job_description": "We are looking for a Senior Python Developer...",
#                 "job_requirements": "5+ years in Python, Django, FastAPI. BSc in Computer Science.",
#                 "job_responsibilities": "Develop backend services, write unit tests...",
#                 "job_location": "Ho Chi Minh City",
#                 "employment_type": "Full-time",
#                 "salary_range": "$2000 - $3500"
#             }
#         }
#     }

# rec_service/schemas/job.py (Cập nhật)
from pydantic import BaseModel, Field
from typing import Optional

class JobPostIngest(BaseModel):
    job_posting_id: str = Field(..., description="ID (UUID) từ JobPosting")
    job_title: str = Field(..., description="Khớp với 'title'")
    
    # Khớp với các trường @Lob
    job_description: Optional[str] = Field(None, description="Khớp với 'description'")
    job_requirements: Optional[str] = Field(None, description="Khớp với 'requirements'")
    benefits: Optional[str] = Field(None, description="Khớp với 'benefits'")
    
    # Các trường văn bản khác
    experience: Optional[str] = Field(None, description="Khớp với 'experience'")
    employment_type: Optional[str] = Field(None, description="Khớp với 'type'")
    
    # Các trường đã được xử lý (tùy chọn)
    job_location: Optional[str] = Field(None, description="Tên địa điểm (đã xử lý)")
    salary_range: Optional[str] = Field(None, description="Chuỗi lương (đã xử lý)")

    class Config:
        from_attributes = True