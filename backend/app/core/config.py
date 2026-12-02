import os
from typing import List
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

class Settings:
    PROJECT_NAME: str = "ScholarInsight - Government Scholarship Analytics and Monitoring System"
    API_V1_STR: str = "/api"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    # Security: Fallback provided for local development, with explicit warning in production
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY", 
        "scholarinsight-dev-secret-key-do-not-use-in-production-2026"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    
    # Database config: Supports SQLite or PostgreSQL
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./data/scholarinsight.db")
    
    # CORS: Explicit allowed origins (no wildcard in production)
    _cors_env = os.getenv("ALLOWED_ORIGINS", "")
    if _cors_env:
        BACKEND_CORS_ORIGINS: List[str] = [origin.strip() for origin in _cors_env.split(",") if origin.strip()]
    else:
        BACKEND_CORS_ORIGINS: List[str] = [
            "http://localhost:5173",
            "http://localhost:3000",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:3000"
        ]
    
    # Base paths
    BASE_DIR: str = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
    DATA_DIR: str = os.path.join(BASE_DIR, "data")
    RAW_DATA_DIR: str = os.path.join(DATA_DIR, "raw")
    PROCESSED_DATA_DIR: str = os.path.join(DATA_DIR, "processed")
    REPORTS_DIR: str = os.path.join(DATA_DIR, "reports")
    MODELS_DIR: str = os.path.join(DATA_DIR, "models")

settings = Settings()

# Ensure directories exist
os.makedirs(settings.DATA_DIR, exist_ok=True)
os.makedirs(settings.RAW_DATA_DIR, exist_ok=True)
os.makedirs(settings.PROCESSED_DATA_DIR, exist_ok=True)
os.makedirs(settings.REPORTS_DIR, exist_ok=True)
os.makedirs(settings.MODELS_DIR, exist_ok=True)
