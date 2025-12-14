"""LLM Provider implementations for all major services."""
import time
import httpx
from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod
import structlog

from openai import OpenAI
from anthropic import Anthropic
import google.generativeai as genai
import cohere
from groq import Groq
import boto3
from botocore.exceptions import ClientError

from models import ModelProvider, LLMResponse
from config import settings

logger = structlog.get_logger()


class BaseProvider(ABC):
    """Base class for all LLM providers."""
    
    def __init__(self, provider: ModelProvider):
        self.provider = provider
        self.logger = logger.bind(provider=provider.value)
        self.failure_count = 0
        self.last_failure_time = None
    
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        model: str,
        max_tokens: Optional[int] = 1000,
        temperature: Optional[float] = 0.7,
        **kwargs
    ) -> LLMResponse:
        """Generate a response from the LLM."""
        pass
    
    def is_circuit_open(self) -> bool:
        """Check if circuit breaker is open."""
        if self.failure_count < settings.circuit_breaker_failure_threshold:
            return True
        
        if self.last_failure_time:
            time_since_failure = time.time() - self.last_failure_time
            if time_since_failure > settings.circuit_breaker_timeout_seconds:
                # Reset circuit breaker
                self.failure_count = 0
                self.last_failure_time = None
                return True
        
        return False
    
    def record_failure(self):
        """Record a failure for circuit breaker."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        self.logger.warning("Provider failure recorded", count=self.failure_count)
    
    def record_success(self):
        """Record a success, resetting failure count."""
        if self.failure_count > 0:
            self.logger.info("Provider recovered")
        self.failure_count = 0
        self.last_failure_time = None


class OpenAIProvider(BaseProvider):
    """OpenAI provider (GPT-4o, GPT-4o-mini, GPT-3.5-turbo, GPT-4-turbo)."""
    
    def __init__(self):
        super().__init__(ModelProvider.OPENAI)
        self.client = OpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url)
        
        # Model pricing per 1K tokens (input/output)
        self.pricing = {
            "gpt-4o": {"input": 0.0025, "output": 0.01},
            "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
            "gpt-4-turbo": {"input": 0.01, "output": 0.03},
            "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
        }
    
    async def generate(
        self,
        prompt: str,
        model: str,
        max_tokens: Optional[int] = 1000,
        temperature: Optional[float] = 0.7,
        **kwargs
    ) -> LLMResponse:
        """Generate using OpenAI API."""
        if not self.is_circuit_open():
            raise Exception("Circuit breaker is open")
        
        start_time = time.time()
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
            )
            
            content = response.choices[0].message.content
            tokens_used = response.usage.total_tokens if response.usage else None
            
            # Calculate cost
            cost = None
            if tokens_used and model in self.pricing:
                input_tokens = response.usage.prompt_tokens
                output_tokens = response.usage.completion_tokens
                cost = (
                    input_tokens * self.pricing[model]["input"] / 1000 +
                    output_tokens * self.pricing[model]["output"] / 1000
                )
            
            latency_ms = (time.time() - start_time) * 1000
            self.record_success()
            
            return LLMResponse(
                content=content,
                model=model,
                provider=self.provider,
                tokens_used=tokens_used,
                latency_ms=latency_ms,
                cost=cost
            )
        except Exception as e:
            self.record_failure()
            self.logger.error("OpenAI generation failed", error=str(e))
            raise


class AnthropicProvider(BaseProvider):
    """Anthropic provider (Claude 3.5 Sonnet, Claude 3 Opus, Claude 3 Sonnet, Claude 3 Haiku)."""
    
    def __init__(self):
        super().__init__(ModelProvider.ANTHROPIC)
        self.client = Anthropic(api_key=settings.anthropic_api_key)
        
        self.pricing = {
            "claude-3-5-sonnet-20241022": {"input": 0.003, "output": 0.015},
            "claude-3-opus-20240229": {"input": 0.015, "output": 0.075},
            "claude-3-sonnet-20240229": {"input": 0.003, "output": 0.015},
            "claude-3-haiku-20240307": {"input": 0.00025, "output": 0.00125},
        }
    
    async def generate(
        self,
        prompt: str,
        model: str,
        max_tokens: Optional[int] = 1000,
        temperature: Optional[float] = 0.7,
        **kwargs
    ) -> LLMResponse:
        """Generate using Anthropic API."""
        if not self.is_circuit_open():
            raise Exception("Circuit breaker is open")
        
        start_time = time.time()
        try:
            response = self.client.messages.create(
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[{"role": "user", "content": prompt}],
                **kwargs
            )
            
            content = response.content[0].text
            tokens_used = response.usage.input_tokens + response.usage.output_tokens
            
            cost = None
            if tokens_used and model in self.pricing:
                cost = (
                    response.usage.input_tokens * self.pricing[model]["input"] / 1000 +
                    response.usage.output_tokens * self.pricing[model]["output"] / 1000
                )
            
            latency_ms = (time.time() - start_time) * 1000
            self.record_success()
            
            return LLMResponse(
                content=content,
                model=model,
                provider=self.provider,
                tokens_used=tokens_used,
                latency_ms=latency_ms,
                cost=cost
            )
        except Exception as e:
            self.record_failure()
            self.logger.error("Anthropic generation failed", error=str(e))
            raise


class GoogleProvider(BaseProvider):
    """Google provider (Gemini Pro, Gemini Ultra, Gemini Flash)."""
    
    def __init__(self):
        super().__init__(ModelProvider.GOOGLE)
        if settings.google_api_key:
            genai.configure(api_key=settings.google_api_key)
        
        self.pricing = {
            "gemini-pro": {"input": 0.0005, "output": 0.0015},
            "gemini-ultra": {"input": 0.0025, "output": 0.01},
            "gemini-flash": {"input": 0.000075, "output": 0.0003},
        }
    
    async def generate(
        self,
        prompt: str,
        model: str,
        max_tokens: Optional[int] = 1000,
        temperature: Optional[float] = 0.7,
        **kwargs
    ) -> LLMResponse:
        """Generate using Google Gemini API."""
        if not self.is_circuit_open():
            raise Exception("Circuit breaker is open")
        
        start_time = time.time()
        try:
            gen_model = genai.GenerativeModel(model)
            response = gen_model.generate_content(
                prompt,
                generation_config={
                    "max_output_tokens": max_tokens,
                    "temperature": temperature,
                    **kwargs
                }
            )
            
            content = response.text
            # Estimate tokens (rough approximation)
            tokens_used = len(prompt.split()) + len(content.split())
            
            cost = None
            if model in self.pricing:
                cost = tokens_used * (self.pricing[model]["input"] + self.pricing[model]["output"]) / 1000
            
            latency_ms = (time.time() - start_time) * 1000
            self.record_success()
            
            return LLMResponse(
                content=content,
                model=model,
                provider=self.provider,
                tokens_used=tokens_used,
                latency_ms=latency_ms,
                cost=cost
            )
        except Exception as e:
            self.record_failure()
            self.logger.error("Google generation failed", error=str(e))
            raise


class CohereProvider(BaseProvider):
    """Cohere provider (Command, Command Light, Command R+)."""
    
    def __init__(self):
        super().__init__(ModelProvider.COHERE)
        self.client = cohere.Client(api_key=settings.cohere_api_key) if settings.cohere_api_key else None
        
        self.pricing = {
            "command": {"input": 0.0015, "output": 0.002},
            "command-light": {"input": 0.0003, "output": 0.0006},
            "command-r-plus": {"input": 0.003, "output": 0.015},
        }
    
    async def generate(
        self,
        prompt: str,
        model: str,
        max_tokens: Optional[int] = 1000,
        temperature: Optional[float] = 0.7,
        **kwargs
    ) -> LLMResponse:
        """Generate using Cohere API."""
        if not self.is_circuit_open():
            raise Exception("Circuit breaker is open")
        
        if not self.client:
            raise Exception("Cohere API key not configured")
        
        start_time = time.time()
        try:
            response = self.client.generate(
                model=model,
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
            )
            
            content = response.generations[0].text
            tokens_used = response.meta.tokens.input_tokens + response.meta.tokens.output_tokens
            
            cost = None
            if model in self.pricing:
                cost = (
                    response.meta.tokens.input_tokens * self.pricing[model]["input"] / 1000 +
                    response.meta.tokens.output_tokens * self.pricing[model]["output"] / 1000
                )
            
            latency_ms = (time.time() - start_time) * 1000
            self.record_success()
            
            return LLMResponse(
                content=content,
                model=model,
                provider=self.provider,
                tokens_used=tokens_used,
                latency_ms=latency_ms,
                cost=cost
            )
        except Exception as e:
            self.record_failure()
            self.logger.error("Cohere generation failed", error=str(e))
            raise


class GroqProvider(BaseProvider):
    """Groq provider (fast inference with Llama, Mixtral, etc.)."""
    
    def __init__(self):
        super().__init__(ModelProvider.GROQ)
        self.client = Groq(api_key=settings.groq_api_key) if settings.groq_api_key else None
        
        self.pricing = {
            "llama-3.1-70b-versatile": {"input": 0.00059, "output": 0.00079},
            "llama-3.1-8b-instant": {"input": 0.00005, "output": 0.00008},
            "mixtral-8x7b-32768": {"input": 0.00024, "output": 0.00024},
        }
    
    async def generate(
        self,
        prompt: str,
        model: str,
        max_tokens: Optional[int] = 1000,
        temperature: Optional[float] = 0.7,
        **kwargs
    ) -> LLMResponse:
        """Generate using Groq API."""
        if not self.is_circuit_open():
            raise Exception("Circuit breaker is open")
        
        if not self.client:
            raise Exception("Groq API key not configured")
        
        start_time = time.time()
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
            )
            
            content = response.choices[0].message.content
            tokens_used = response.usage.total_tokens if response.usage else None
            
            cost = None
            if tokens_used and model in self.pricing:
                input_tokens = response.usage.prompt_tokens
                output_tokens = response.usage.completion_tokens
                cost = (
                    input_tokens * self.pricing[model]["input"] / 1000 +
                    output_tokens * self.pricing[model]["output"] / 1000
                )
            
            latency_ms = (time.time() - start_time) * 1000
            self.record_success()
            
            return LLMResponse(
                content=content,
                model=model,
                provider=self.provider,
                tokens_used=tokens_used,
                latency_ms=latency_ms,
                cost=cost
            )
        except Exception as e:
            self.record_failure()
            self.logger.error("Groq generation failed", error=str(e))
            raise


class OllamaProvider(BaseProvider):
    """Ollama provider (local models: Llama, Mistral, Mixtral, etc.)."""
    
    def __init__(self):
        super().__init__(ModelProvider.OLLAMA)
        self.base_url = settings.ollama_base_url
        self.pricing = {}  # Local models are free
    
    async def generate(
        self,
        prompt: str,
        model: str,
        max_tokens: Optional[int] = 1000,
        temperature: Optional[float] = 0.7,
        **kwargs
    ) -> LLMResponse:
        """Generate using Ollama API."""
        if not self.is_circuit_open():
            raise Exception("Circuit breaker is open")
        
        start_time = time.time()
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": model,
                        "prompt": prompt,
                        "options": {
                            "num_predict": max_tokens,
                            "temperature": temperature,
                            **kwargs
                        }
                    }
                )
                response.raise_for_status()
                result = response.json()
                
                content = result.get("response", "")
                # Estimate tokens
                tokens_used = len(prompt.split()) + len(content.split())
                
                latency_ms = (time.time() - start_time) * 1000
                self.record_success()
                
                return LLMResponse(
                    content=content,
                    model=model,
                    provider=self.provider,
                    tokens_used=tokens_used,
                    latency_ms=latency_ms,
                    cost=0.0  # Free
                )
        except Exception as e:
            self.record_failure()
            self.logger.error("Ollama generation failed", error=str(e))
            raise


class ProviderRegistry:
    """Registry for all LLM providers."""
    
    def __init__(self):
        self.providers: Dict[ModelProvider, BaseProvider] = {}
        self._initialize_providers()
    
    def _initialize_providers(self):
        """Initialize all available providers."""
        try:
            if settings.openai_api_key:
                self.providers[ModelProvider.OPENAI] = OpenAIProvider()
        except Exception as e:
            logger.warning("OpenAI provider not available", error=str(e))
        
        try:
            if settings.anthropic_api_key:
                self.providers[ModelProvider.ANTHROPIC] = AnthropicProvider()
        except Exception as e:
            logger.warning("Anthropic provider not available", error=str(e))
        
        try:
            if settings.google_api_key:
                self.providers[ModelProvider.GOOGLE] = GoogleProvider()
        except Exception as e:
            logger.warning("Google provider not available", error=str(e))
        
        try:
            if settings.cohere_api_key:
                self.providers[ModelProvider.COHERE] = CohereProvider()
        except Exception as e:
            logger.warning("Cohere provider not available", error=str(e))
        
        try:
            if settings.groq_api_key:
                self.providers[ModelProvider.GROQ] = GroqProvider()
        except Exception as e:
            logger.warning("Groq provider not available", error=str(e))
        
        try:
            if hasattr(settings, 'mistral_api_key') and settings.mistral_api_key:
                self.providers[ModelProvider.MISTRAL] = MistralProvider()
        except Exception as e:
            logger.warning("Mistral provider not available", error=str(e))
        
        try:
            if hasattr(settings, 'together_api_key') and settings.together_api_key:
                self.providers[ModelProvider.TOGETHER] = TogetherProvider()
        except Exception as e:
            logger.warning("Together provider not available", error=str(e))
        
        try:
            if hasattr(settings, 'perplexity_api_key') and settings.perplexity_api_key:
                self.providers[ModelProvider.PERPLEXITY] = PerplexityProvider()
        except Exception as e:
            logger.warning("Perplexity provider not available", error=str(e))
        
        try:
            if hasattr(settings, 'fireworks_api_key') and settings.fireworks_api_key:
                self.providers[ModelProvider.FIREWORKS] = FireworksProvider()
        except Exception as e:
            logger.warning("Fireworks provider not available", error=str(e))
        
        try:
            if hasattr(settings, 'azure_openai_api_key') and settings.azure_openai_api_key:
                # Azure OpenAI uses same enum but different provider instance
                self.providers[ModelProvider.OPENAI] = AzureOpenAIProvider()
        except Exception as e:
            logger.warning("Azure OpenAI provider not available", error=str(e))
        
        try:
            if hasattr(settings, 'aws_region') and settings.aws_region:
                self.providers[ModelProvider.OPENAI] = AWSBedrockProvider()  # Uses OpenAI enum
        except Exception as e:
            logger.warning("AWS Bedrock provider not available", error=str(e))
        
        try:
            if hasattr(settings, 'deepseek_api_key') and settings.deepseek_api_key:
                self.providers[ModelProvider.OPENAI] = DeepSeekProvider()  # Uses OpenAI enum
        except Exception as e:
            logger.warning("DeepSeek provider not available", error=str(e))
        
        # Ollama is always available (local)
        try:
            self.providers[ModelProvider.OLLAMA] = OllamaProvider()
        except Exception as e:
            logger.warning("Ollama provider not available", error=str(e))
        
        logger.info("Providers initialized", count=len(self.providers))
    
    def get_provider(self, provider: ModelProvider) -> Optional[BaseProvider]:
        """Get a provider by type."""
        return self.providers.get(provider)
    
    def get_all_providers(self) -> Dict[ModelProvider, BaseProvider]:
        """Get all registered providers."""
        return self.providers


# Global registry instance
provider_registry = ProviderRegistry()

