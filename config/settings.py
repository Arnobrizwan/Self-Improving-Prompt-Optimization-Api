"""Application configuration and settings."""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    DATABASE_URL: Optional[str] = None  # Must be set via environment variable
    
    # Redis
    REDIS_URL: Optional[str] = None  # Must be set via environment variable
    
    # LLM Provider API Keys
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    
    # Judge LLM Configuration
    JUDGE_OPENAI_API_KEY: Optional[str] = None
    JUDGE_MODEL: str = "gpt-3.5-turbo"  # Default to more accessible model
    JUDGE_TEMPERATURE: float = 0.0
    
    # Security
    SECRET_KEY: Optional[str] = None  # Must be set via environment variable
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Application Settings
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    API_PREFIX: str = "/api/v1"
    CORS_ORIGINS: Optional[str] = None  # Comma-separated list of allowed origins
    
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
    
    # Evaluation Settings
    EVALUATION_PASS_THRESHOLD: float = 0.5  # Minimum score to pass evaluation
    JUDGE_MAX_TOKENS: int = 500  # Max tokens for judge responses
    JUDGE_RESPONSE_TRUNCATE_LENGTH: int = 200  # Truncate judge response to this length
    JUDGE_DEFAULT_SCORE: float = 0.5  # Default score if extraction fails
    
    # LLM Generation Settings
    DEFAULT_TEMPERATURE: float = 0.7
    DEFAULT_MAX_TOKENS: int = 2000
    EXPLAINER_MAX_TOKENS: int = 300
    EXPLAINER_TEMPERATURE: float = 0.7
    FAILURE_ANALYZER_MAX_TOKENS: int = 2000
    FAILURE_ANALYZER_TEMPERATURE: float = 0.7
    PROMPT_GENERATOR_MAX_TOKENS: int = 2000
    COMPARISON_JUDGE_MAX_TOKENS: int = 1000
    
    # Default Models
    DEFAULT_OPENAI_MODEL: str = "gpt-3.5-turbo"
    DEFAULT_ANTHROPIC_MODEL: str = "claude-3-haiku-20240307"
    DEFAULT_PROVIDER: str = "openai"
    
    # Output Truncation
    OUTPUT_TRUNCATE_LENGTH: int = 500  # Truncate long outputs in analysis
    REASON_TRUNCATE_LENGTH: int = 200  # Truncate reason strings
    
    # Pagination Defaults
    DEFAULT_PAGE_SIZE: int = 100
    MAX_PAGE_SIZE: int = 1000
    DEFAULT_TOP_RESULTS: int = 10  # Top N results for regressions/failures
    DEFAULT_TOP_COMPARISON_RESULTS: int = 20  # Top N for comparison endpoints
    
    # Cache Settings
    CACHE_KEY_MAX_LENGTH: int = 200
    CACHE_DEFAULT_TTL_DAYS: int = 7
    
    # Validation Settings
    MIN_TEMPLATE_LENGTH: int = 10  # Minimum template length for validation
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()

