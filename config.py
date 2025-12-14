"""Configuration management for the LLM Gateway."""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # API Keys
    openai_api_key: Optional[str] = None
    openai_base_url: str = "https://api.openai.com/v1"
    anthropic_api_key: Optional[str] = None
    google_api_key: Optional[str] = None
    cohere_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None
    mistral_api_key: Optional[str] = None
    together_api_key: Optional[str] = None
    perplexity_api_key: Optional[str] = None
    fireworks_api_key: Optional[str] = None
    deepseek_api_key: Optional[str] = None
    
    # Azure OpenAI
    azure_openai_api_key: Optional[str] = None
    azure_openai_endpoint: Optional[str] = None
    azure_openai_api_version: str = "2024-02-15-preview"
    
    # AWS Bedrock
    aws_region: Optional[str] = None
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    
    # Local Models
    ollama_base_url: str = "http://localhost:11434"
    
    # Redis Configuration
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    
    # Qdrant Configuration
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    
    # Router Configuration
    shadow_testing_enabled: bool = True
    shadow_testing_percentage: float = 5.0
    cache_enabled: bool = True
    cache_ttl_seconds: int = 3600
    circuit_breaker_failure_threshold: int = 5
    circuit_breaker_timeout_seconds: int = 60
    
    # Cost Tracking
    track_costs: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

