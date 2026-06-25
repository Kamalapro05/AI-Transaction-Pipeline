from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache

class Settings(BaseSettings):
    # CRITICAL FIX: Tell Pydantic to read .env and IGNORE extra variables like POSTGRES_USER
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8", 
        extra="ignore"
    )

    DATABASE_URL: str
    REDIS_URL: str
    GEMINI_API_KEY: str = "dummy_key" # Fallback if not set in .env yet
    
    # Celery Config
    CELERY_BROKER_URL: str = ""
    CELERY_RESULT_BACKEND: str = ""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Map REDIS_URL to Celery URLs if not explicitly set
        if not self.CELERY_BROKER_URL:
            self.CELERY_BROKER_URL = self.REDIS_URL
        if not self.CELERY_RESULT_BACKEND:
            self.CELERY_RESULT_BACKEND = self.REDIS_URL

@lru_cache()
def get_settings():
    return Settings()

settings = get_settings()