"""Data models for the LLM Gateway."""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


class ModelProvider(str, Enum):
    """Supported LLM providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    COHERE = "cohere"
    GROQ = "groq"
    OLLAMA = "ollama"
    MISTRAL = "mistral"
    TOGETHER = "together"
    PERPLEXITY = "perplexity"
    FIREWORKS = "fireworks"


class ComplexityLevel(str, Enum):
    """Complexity levels for routing."""
    SIMPLE = "simple"      # Score < 0.3
    MEDIUM = "medium"      # Score 0.3 - 0.7
    COMPLEX = "complex"    # Score > 0.7


class PromptRequest(BaseModel):
    """Request model for chat completions."""
    query: str = Field(..., description="The user's prompt")
    max_tokens: Optional[int] = Field(1000, description="Maximum tokens in response")
    temperature: Optional[float] = Field(0.7, description="Sampling temperature")
    stream: Optional[bool] = Field(False, description="Whether to stream the response")
    model_override: Optional[str] = Field(None, description="Override automatic routing")
    user_id: Optional[str] = Field(None, description="User identifier for tracking")
    template_id: Optional[str] = Field(None, description="Prompt template ID")
    template_variables: Optional[Dict[str, str]] = Field(None, description="Template variables")
    post_process: Optional[List[str]] = Field(None, description="Post-processing operations")


class ComplexityAnalysis(BaseModel):
    """Result of complexity analysis."""
    level: ComplexityLevel
    score: float = Field(..., ge=0.0, le=1.0, description="Complexity score")
    reason: str = Field(..., description="Reason for the classification")
    confidence: float = Field(..., ge=0.0, le=1.0)
    latency_ms: float = Field(..., description="Analysis latency in milliseconds")
    labels: Dict[str, float] = Field(default_factory=dict, description="Label probabilities")


class RouterDecision(BaseModel):
    """Router's decision on which model to use."""
    selected_model: str
    provider: ModelProvider
    complexity_analysis: ComplexityAnalysis
    fallback_models: List[str] = Field(default_factory=list)
    estimated_cost: Optional[float] = None
    estimated_latency_ms: Optional[float] = None


class LLMResponse(BaseModel):
    """Response from an LLM provider."""
    content: str
    model: str
    provider: ModelProvider
    tokens_used: Optional[int] = None
    latency_ms: float
    cost: Optional[float] = None
    cached: bool = False


class GatewayResponse(BaseModel):
    """Final response from the gateway."""
    response: str
    router_decision: RouterDecision
    llm_response: LLMResponse
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CostStats(BaseModel):
    """Cost statistics."""
    total_requests: int
    total_tokens: int
    total_cost: float
    cost_if_all_gpt4: float
    savings_percentage: float
    cost_by_provider: Dict[str, float] = Field(default_factory=dict)
    cost_by_model: Dict[str, float] = Field(default_factory=dict)

