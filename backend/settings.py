"""
Backend Settings Module

Configuration management for the FastAPI backend using Pydantic settings.
All environment variables and configuration options are centralized here.
"""

from pydantic_settings import BaseSettings
from typing import List, Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Database Configuration
    database_url: str = "postgresql://user:password@localhost:5432/scraper_db"
    database_host: str = "localhost"
    database_port: int = 5432
    database_name: str = "scraper_db"
    database_user: str = "user"
    database_password: str = "password"
    
    # API Configuration
    api_title: str = "Generic Scraper API"
    api_description: str = "A generic web scraping system with filter matching and notifications"
    api_version: str = "1.0.0"
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    debug: bool = True
    
    # Security
    api_secret_key: str = "your-secret-key-change-this-in-production"
    access_token_expire_minutes: int = 30
    
    # CORS Configuration
    allowed_origins: List[str] = ["http://localhost:3000", "http://localhost:8000"]
    allow_credentials: bool = True
    allowed_methods: List[str] = ["*"]
    allowed_headers: List[str] = ["*"]
    
    # WhatsApp/Twilio Configuration
    twilio_account_sid: Optional[str] = None
    twilio_auth_token: Optional[str] = None
    twilio_whatsapp_from: str = "whatsapp:+14155238886"
    twilio_phone_number: Optional[str] = None
    
    # Redis Configuration (Optional)
    redis_url: Optional[str] = None
    redis_host: str = "localhost"
    redis_port: int = 6379
    
    # Filter Engine Configuration
    max_filters_per_user: int = 50
    filter_cache_ttl: int = 300  # seconds
    
    # Notification Configuration
    notification_rate_limit: int = 10  # messages per hour per user
    notification_retry_attempts: int = 3
    
    # Logging Configuration
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Create global settings instance
settings = Settings()


def get_database_url() -> str:
    """
    Get the database URL for SQLAlchemy
    """
    if settings.database_url and settings.database_url != "postgresql://user:password@localhost:5432/scraper_db":
        return settings.database_url
    
    # Construct from individual components
    return f"postgresql://{settings.database_user}:{settings.database_password}@{settings.database_host}:{settings.database_port}/{settings.database_name}"


def get_settings() -> Settings:
    """
    Dependency function to get settings instance
    """
    return settings