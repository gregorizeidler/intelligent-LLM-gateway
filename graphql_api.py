"""GraphQL API for Intelligent LLM Gateway."""
from typing import Optional, List
import strawberry
from strawberry.fastapi import GraphQLRouter
import structlog

from models import PromptRequest, ModelProvider
from router import router
from providers import provider_registry
from cache import semantic_cache
from cost_tracker import cost_tracker
from database import db

logger = structlog.get_logger()


@strawberry.type
class ComplexityAnalysis:
    level: str
    score: float
    reason: str
    confidence: float
    latency_ms: float


@strawberry.type
class LLMResponseType:
    content: str
    model: str
    provider: str
    tokens_used: Optional[int]
    latency_ms: float
    cost: Optional[float]
    cached: bool


@strawberry.type
class RouterDecision:
    selected_model: str
    provider: str
    complexity_analysis: ComplexityAnalysis
    estimated_cost: Optional[float]
    estimated_latency_ms: Optional[float]


@strawberry.type
class ChatCompletionResponse:
    response: str
    router_decision: RouterDecision
    llm_response: LLMResponseType
    cached: bool
    quality_score: Optional[float]


@strawberry.type
class CostStats:
    total_requests: int
    total_tokens: int
    total_cost: float
    cost_if_all_gpt4: float
    savings_percentage: float


@strawberry.type
class ProviderStatus:
    provider: str
    available: bool
    failure_count: int


@strawberry.input
class ChatInput:
    query: str
    max_tokens: Optional[int] = 1000
    temperature: Optional[float] = 0.7
    model_override: Optional[str] = None
    user_id: Optional[str] = None


@strawberry.type
class Query:
    @strawberry.field
    async def health(self) -> str:
        """Health check."""
        return "healthy"
    
    @strawberry.field
    async def stats(self) -> CostStats:
        """Get cost statistics."""
        stats = cost_tracker.get_stats()
        return CostStats(
            total_requests=stats.total_requests,
            total_tokens=stats.total_tokens,
            total_cost=stats.total_cost,
            cost_if_all_gpt4=stats.cost_if_all_gpt4,
            savings_percentage=stats.savings_percentage
        )
    
    @strawberry.field
    async def providers(self) -> List[ProviderStatus]:
        """List providers."""
        providers = []
        for provider_type, provider_instance in provider_registry.get_all_providers().items():
            providers.append(ProviderStatus(
                provider=provider_type.value,
                available=provider_instance.is_circuit_open(),
                failure_count=provider_instance.failure_count
            ))
        return providers


@strawberry.type
class Mutation:
    @strawberry.mutation
    async def chat_completion(self, input: ChatInput) -> ChatCompletionResponse:
        """Chat completion mutation."""
        from main import intelligent_router
        from fastapi import Request
        from starlette.requests import Request as StarletteRequest
        
        request = PromptRequest(
            query=input.query,
            max_tokens=input.max_tokens,
            temperature=input.temperature,
            model_override=input.model_override,
            user_id=input.user_id
        )
        
        # Create mock request object
        mock_request = type('MockRequest', (), {'state': type('State', (), {'user_id': input.user_id})()})()
        
        # Call main router
        result = await intelligent_router(request, None, mock_request)
        
        return ChatCompletionResponse(
            response=result.response,
            router_decision=RouterDecision(
                selected_model=result.router_decision.selected_model,
                provider=result.router_decision.provider.value,
                complexity_analysis=ComplexityAnalysis(
                    level=result.router_decision.complexity_analysis.level.value,
                    score=result.router_decision.complexity_analysis.score,
                    reason=result.router_decision.complexity_analysis.reason,
                    confidence=result.router_decision.complexity_analysis.confidence,
                    latency_ms=result.router_decision.complexity_analysis.latency_ms
                ),
                estimated_cost=result.router_decision.estimated_cost,
                estimated_latency_ms=result.router_decision.estimated_latency_ms
            ),
            llm_response=LLMResponseType(
                content=result.llm_response.content,
                model=result.llm_response.model,
                provider=result.llm_response.provider.value,
                tokens_used=result.llm_response.tokens_used,
                latency_ms=result.llm_response.latency_ms,
                cost=result.llm_response.cost,
                cached=result.llm_response.cached
            ),
            cached=result.metadata.get("cached", False),
            quality_score=result.metadata.get("quality_score")
        )


schema = strawberry.Schema(query=Query, mutation=Mutation)
graphql_app = GraphQLRouter(schema)

