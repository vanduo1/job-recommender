from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    DATABASE_URL: str
    MODEL_DIMENSIONS: int = 88
    VECTORIZER_PATH: str = "model_artifacts/vectorizer.joblib"

    class Config:
        env_file = ".env"

@lru_cache() # Cache settings để không đọc file .env nhiều lần
def get_settings():
    return Settings()