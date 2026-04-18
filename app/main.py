from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.api import  admin, recommendations
from app.services.recommendation_engine import RecommendationEngine
from app.core.config import get_settings




@asynccontextmanager
async def lifespan(app: FastAPI):
    # Khởi động: Tải (hoặc tạo) engine 1 lần
    print("Ứng dụng khởi động... Tải RecommendationEngine.")
    settings = get_settings()
    print(settings.MODEL_DIMENSIONS) 
    app.state.engine = RecommendationEngine(settings=settings)
    yield
    # Tắt:
    print("Ứng dụng tắt.")

app = FastAPI(
    title="Dịch vụ Gợi ý Việc làm (Microservice)",
    description="API cung cấp gợi ý việc làm dựa trên TF-IDF và pgvector.",
    version="1.0.0",
    lifespan=lifespan
)


app.include_router(admin.router, prefix="/api/v1/admin", tags=["4. Admin (Training)"])
app.include_router(recommendations.router, prefix="/api/v1/recommendations", tags=["5. Recommendations (Data Out)"])

@app.get("/", tags=["Health Check"])
async def root():
    return {"status": "OK", "message": "Welcome to the Recommendation Service!"}