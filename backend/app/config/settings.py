"""
Application Configuration Module
Loads all environment variables and defines system constraints.
"""
from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = "AI Code Documentation Generator"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]

    # API Keys
    GEMINI_API_KEY: str
    GEMINI_FLASH: str
    GEMINI_PRO: str


    # Rate Limiting - Global
    MAX_CONCURRENT_LLM_CALLS: int = 5

    # Rate Limiting - Gemini 2.5 Pro
    GEMINI_PRO_RPM: int = 2  # Requests Per Minute
    GEMINI_PRO_RPD: int = 50  # Requests Per Day

    # Rate Limiting - Gemini 2.5 Flash
    GEMINI_FLASH_RPM: int = 10
    GEMINI_FLASH_RPD: int = 250

    # Storage
    TEMP_REPOS_DIR: str = "temp_repos"

    # Timeouts (seconds)
    GITHUB_CLONE_TIMEOUT: int = 300
    LLM_REQUEST_TIMEOUT: int = 120

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """
    Cached settings instance.
    Use this function to access settings throughout the application.
    """
    return Settings()