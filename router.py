"""Intelligent Router for LLM Gateway."""
from typing import List, Optional, Dict, Tuple
import structlog

from models import (
    ComplexityLevel, RouterDecision, ModelProvider,
    PromptRequest, LLMResponse
)
from complexity_analyzer import ComplexityAnalyzer
from providers import provider_registry
from config import settings

logger = structlog.get_logger()


class ModelRouter:
    """Intelligent router that selects the best model based on complexity."""
    
    def __init__(self):
        self.analyzer = ComplexityAnalyzer()
        self.logger = logger.bind(component="router")
        
        # Model routing configuration
        # Format: (provider, model_name, estimated_cost_per_1k_tokens)
        self.model_routes = {
            ComplexityLevel.SIMPLE: [
                # Local/Fast/Cheap models
                (ModelProvider.OLLAMA, "llama3:8b", 0.0),
                (ModelProvider.GROQ, "llama-3.1-8b-instant", 0.00008),
                (ModelProvider.OPENAI, "gpt-4o-mini", 0.0006),
                (ModelProvider.ANTHROPIC, "claude-3-haiku-20240307", 0.00125),
                (ModelProvider.GOOGLE, "gemini-flash", 0.0003),
            ],
            ComplexityLevel.MEDIUM: [
                # Mid-tier models
                (ModelProvider.OPENAI, "gpt-3.5-turbo", 0.0015),
                (ModelProvider.ANTHROPIC, "claude-3-haiku-20240307", 0.00125),
                (ModelProvider.GOOGLE, "gemini-pro", 0.0015),
                (ModelProvider.GROQ, "mixtral-8x7b-32768", 0.00024),
                (ModelProvider.COHERE, "command-light", 0.0006),
            ],
            ComplexityLevel.COMPLEX: [
                # High-end models
                (ModelProvider.OPENAI, "gpt-4o", 0.01),
                (ModelProvider.ANTHROPIC, "claude-3-5-sonnet-20241022", 0.015),
                (ModelProvider.OPENAI, "gpt-4-turbo", 0.03),
                (ModelProvider.ANTHROPIC, "claude-3-opus-20240229", 0.075),
                (ModelProvider.GOOGLE, "gemini-ultra", 0.01),
                (ModelProvider.COHERE, "command-r-plus", 0.015),
            ],
        }
    
    def route(self, request: PromptRequest, analysis: Optional[ComplexityAnalysis] = None) -> RouterDecision:
        """
        Route a request to the appropriate model.
        
        Args:
            request: The prompt request
            analysis: Optional pre-computed complexity analysis
            
        Returns:
            RouterDecision with selected model and fallbacks
        """
        # Analyze complexity if not provided
        if analysis is None:
            analysis = self.analyzer.score_prompt(request.query)
        
        # Override model if specified
        if request.model_override:
            # Parse model override (format: "provider:model" or just "model")
            provider, model = self._parse_model_override(request.model_override)
            return RouterDecision(
                selected_model=model,
                provider=provider,
                complexity_analysis=analysis,
                fallback_models=[],
                estimated_cost=self._estimate_cost(provider, model, len(request.query.split())),
                estimated_latency_ms=self._estimate_latency(provider, model, analysis.level)
            )
        
        # Select model based on complexity level
        level = analysis.level
        routes = self.model_routes.get(level, self.model_routes[ComplexityLevel.MEDIUM])
        
        # Try routes in order until we find an available provider
        selected_provider = None
        selected_model = None
        fallback_models = []
        
        for provider, model, _ in routes:
            provider_instance = provider_registry.get_provider(provider)
            if provider_instance and provider_instance.is_circuit_open():
                if selected_provider is None:
                    selected_provider = provider
                    selected_model = model
                else:
                    fallback_models.append(f"{provider.value}:{model}")
        
        # If no provider available, use first fallback
        if selected_provider is None and routes:
            selected_provider, selected_model, _ = routes[0]
            self.logger.warning("No available providers, using first route", provider=selected_provider.value)
        
        if selected_provider is None:
            raise Exception("No available LLM providers")
        
        return RouterDecision(
            selected_model=selected_model,
            provider=selected_provider,
            complexity_analysis=analysis,
            fallback_models=fallback_models,
            estimated_cost=self._estimate_cost(selected_provider, selected_model, len(request.query.split())),
            estimated_latency_ms=self._estimate_latency(selected_provider, selected_model, level)
        )
    
    def _parse_model_override(self, model_override: str) -> Tuple[ModelProvider, str]:
        """Parse model override string."""
        if ":" in model_override:
            provider_str, model = model_override.split(":", 1)
            try:
                provider = ModelProvider(provider_str.lower())
                return provider, model
            except ValueError:
                # Default to OpenAI if provider not recognized
                return ModelProvider.OPENAI, model_override
        else:
            # Default to OpenAI
            return ModelProvider.OPENAI, model_override
    
    def _estimate_cost(self, provider: ModelProvider, model: str, input_tokens: int) -> float:
        """Estimate cost for a request."""
        # Rough estimation based on average output length
        estimated_output_tokens = input_tokens * 2  # Assume 2x output
        total_tokens = input_tokens + estimated_output_tokens
        
        # Get pricing from provider if available
        provider_instance = provider_registry.get_provider(provider)
        if provider_instance and hasattr(provider_instance, 'pricing'):
            if model in provider_instance.pricing:
                pricing = provider_instance.pricing[model]
                return (
                    input_tokens * pricing.get("input", 0) / 1000 +
                    estimated_output_tokens * pricing.get("output", 0) / 1000
                )
        
        return 0.0
    
    def _estimate_latency(self, provider: ModelProvider, model: str, complexity: ComplexityLevel) -> float:
        """Estimate latency in milliseconds."""
        # Base latencies (rough estimates)
        base_latencies = {
            ModelProvider.OLLAMA: 2000,  # Local, slower
            ModelProvider.GROQ: 500,     # Very fast
            ModelProvider.OPENAI: 1500,
            ModelProvider.ANTHROPIC: 2000,
            ModelProvider.GOOGLE: 1800,
            ModelProvider.COHERE: 1200,
        }
        
        base = base_latencies.get(provider, 1500)
        
        # Adjust for complexity
        complexity_multiplier = {
            ComplexityLevel.SIMPLE: 0.8,
            ComplexityLevel.MEDIUM: 1.0,
            ComplexityLevel.COMPLEX: 1.5,
        }.get(complexity, 1.0)
        
        return base * complexity_multiplier


# Global router instance
router = ModelRouter()

