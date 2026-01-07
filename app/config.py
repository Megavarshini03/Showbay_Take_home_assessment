"""
Configuration Management
Loads and validates environment variables
"""
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    DATABASE_URL: str

    GEMINI_API_KEY: str
    GEMINI_API_URL: str = (
        "https://generativelanguage.googleapis.com/"
        "v1/models/gemini-2.5-flash:generateContent"
    )

    APP_NAME: str = "FastAPI Task AI"
    DEBUG: bool = False

    
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """
    Cached settings instance
    Using lru_cache ensures we only load .env once
    """
    return Settings()