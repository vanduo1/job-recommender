# rec_service/schemas/events.py
from pydantic import BaseModel, Field
from typing import Optional
from datetime import date

"""
Các Pydantic model này "phản chiếu" các Entity của Spring Boot.
Chúng ta mong đợi Spring Boot sẽ gửi 'user_id' (job_seeker_id)
và ID của chính đối tượng đó (ví dụ: skill_id) trong mỗi sự kiện.
"""

class SkillEvent(BaseModel):
    user_id: str = Field(..., description="ID của JobSeeker (UUID string)")
    skill_id: str = Field(..., description="ID của Skill (UUID string)")
    name: Optional[str] = None
    level: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None

class ExperienceEvent(BaseModel):
    user_id: str = Field(..., description="ID của JobSeeker (UUID string)")
    experience_id: str = Field(..., description="ID của WorkExperience (UUID string)")
    company_name: Optional[str] = None
    position: Optional[str] = None
    description: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None

class EducationEvent(BaseModel):
    user_id: str = Field(..., description="ID của JobSeeker (UUID string)")
    education_id: str = Field(..., description="ID của Education (UUID string)")
    school_name: Optional[str] = None
    degree: Optional[str] = None
    major: Optional[str] = None
    grade: Optional[float] = None
    description: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None

class CertificationEvent(BaseModel):
    user_id: str = Field(..., description="ID của JobSeeker (UUID string)")
    certification_id: str = Field(..., description="ID của Certification (UUID string)")
    name: Optional[str] = None
    issuer: Optional[str] = None
    description: Optional[str] = None

class ProjectEvent(BaseModel):
    user_id: str = Field(..., description="ID của JobSeeker (UUID string)")
    project_id: str = Field(..., description="ID của Project (UUID string)")
    name: Optional[str] = None
    description: Optional[str] = None
    role: Optional[str] = None
    result: Optional[str] = None