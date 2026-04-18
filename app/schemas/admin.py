# rec_service/schemas/admin.py

from pydantic import BaseModel, Field

class TrainStatusResponse(BaseModel):
    """
    Schema trả về trạng thái sau khi huấn luyện mô hình.
    """
    status: str = Field(..., example="trained_success")
    message: str = Field(..., example="Huấn luyện mô hình thành công.")
    total_jobs: int = Field(..., description="Tổng số job đã được vector hóa", example=1050)