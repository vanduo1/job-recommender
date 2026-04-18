from pydantic import BaseModel, Field
from typing import Literal

InteractionType = Literal['apply', 'view', 'save']

class InteractionEvent(BaseModel):
    user_id: str = Field(..., description="ID của ứng viên")
    job_posting_id: str = Field(..., description="ID của tin tuyển dụng")
    interaction_type: InteractionType = Field(default='apply')

    class Config:
        schema_extra = {
            "example": {
                "user_id": "candidate_456",
                "job_posting_id": "jp_python_001",
                "interaction_type": "apply"
            }
        }