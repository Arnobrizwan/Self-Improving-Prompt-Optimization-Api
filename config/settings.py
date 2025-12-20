"""Application configuration and settings."""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    DATABASE_URL: str = "postgresql://promptopt:promptopt@localhost:5432/promptopt_db"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # LLM Provider API Keys
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    
    # Judge LLM Configuration
    JUDGE_OPENAI_API_KEY: Optional[str] = None
    JUDGE_MODEL: str = "gpt-4"
    JUDGE_TEMPERATURE: float = 0.0
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Application Settings
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    API_PREFIX: str = "/api/v1"
    
    # Cost Controls
    MAX_COST_PER_IMPROVEMENT_CYCLE: float = 10.0
    MAX_COST_PER_EVALUATION: float = 5.0
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_PER_HOUR: int = 1000
    
    # Promotion Rules (defaults, can be overridden per prompt)
    DEFAULT_MIN_IMPROVEMENT_THRESHOLD: float = 0.05
    DEFAULT_MIN_FORMAT_PASS_RATE: float = 0.95
    REQUIRE_STATISTICAL_SIGNIFICANCE: bool = False
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()

