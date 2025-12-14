"""Main FastAPI application for Intelligent LLM Gateway."""
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import os
import structlog
import uvicorn
import time
from typing import Optional

from models import PromptRequest, GatewayResponse, CostStats, ModelProvider
from router import router
from providers import provider_registry
from cache import semantic_cache
from shadow_testing import shadow_tester
from cost_tracker import cost_tracker
from config import settings
from database import db
from auth import api_key_manager
from middleware import RateLimitMiddleware, AuthMiddleware
from metrics import (
    record_request, record_llm_request, record_cache_hit, record_cache_miss,
    record_complexity_score, get_metrics_response
)
from streaming import stream_llm_response, create_streaming_response
from templates import template_manager
from adaptive_router import adaptive_router
from cost_optimizer import cost_optimizer
from quality_scorer import quality_scorer
from retry import retry_with_backoff, PROVIDER_RETRY_CONFIGS
from ensemble import ensemble_voter
from injection_detector import injection_detector
from workflow import workflow_executor
from post_processor import post_processor
from batch_processor import batch_processor
from cost_forecaster import cost_forecaster
from webhooks import webhook_manager
from typing import List, Dict
from graphql_api import graphql_app
from tenant_manager import tenant_manager
from event_bus import event_bus, Event, EventType
from s3_storage import s3_storage
from ensemble import ensemble_voter
from injection_detector import injection_detector
from workflow import workflow_executor
from post_processor import post_processor
from batch_processor import batch_processor
from cost_forecaster import cost_forecaster
from webhooks import webhook_manager

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

app = FastAPI(
    title="Intelligent LLM Gateway",
    description="An intelligent routing gateway that selects the optimal LLM based on prompt complexity",
    version="1.0.0"
)

# Add GraphQL endpoint
app.include_router(graphql_app, prefix="/graphql")

# Serve dashboard
dashboard_dir = os.path.join(os.path.dirname(__file__), "dashboard", "static")
if os.path.exists(dashboard_dir):
    app.mount("/dashboard", StaticFiles(directory=dashboard_dir), name="dashboard")
    
    @app.get("/dashboard")
    async def dashboard():
        """Serve dashboard HTML."""
        return FileResponse(os.path.join(dashboard_dir, "index.html"))

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add rate limiting and auth middleware (optional - can be disabled)
if settings.track_costs:  # Use as flag for enabling auth
    app.add_middleware(RateLimitMiddleware)
    # app.add_middleware(AuthMiddleware)  # Uncomment to enable auth


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("Starting Intelligent LLM Gateway")
    logger.info("Providers available", count=len(provider_registry.get_all_providers()))
    logger.info("Cache enabled", enabled=semantic_cache.cache_enabled)
    logger.info("Shadow testing enabled", enabled=shadow_tester.enabled)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "providers": len(provider_registry.get_all_providers()),
        "cache_enabled": semantic_cache.cache_enabled,
    }


@app.post("/v1/chat/completions", response_model=GatewayResponse)
async def intelligent_router(
    request: PromptRequest,
    background_tasks: BackgroundTasks,
    http_request: Request
):
    """
    Main endpoint for intelligent LLM routing.
    
    Now with: streaming, quality scoring, adaptive routing, persistence, and more!
    """
    start_time = time.time()
    user_id = getattr(http_request.state, 'user_id', request.user_id)
    
    logger.info("Received request", user_id=user_id)
    
    try:
        # Step 0: Prompt injection detection
        injection_check = injection_detector.detect(request.query)
        if injection_check["is_injection"]:
            logger.warning("Prompt injection detected", risk_score=injection_check["risk_score"])
            await event_bus.publish(Event(
                event_type=EventType.INJECTION_DETECTED,
                data={"risk_score": injection_check["risk_score"], "query": request.query[:100]},
                tenant_id=tenant_id,
                user_id=user_id
            ))
            raise HTTPException(
                status_code=400,
                detail=f"Prompt injection detected. Risk score: {injection_check['risk_score']:.2f}"
            )
        
        # Use sanitized prompt if medium risk
        final_query = injection_check.get("sanitized_prompt", request.query)
        
        # Check budget before processing
        if user_id:
            budget_check = cost_optimizer.check_budget(user_id, 0.0)
            if budget_check.get("alert"):
                logger.warning("Budget alert", user_id=user_id, **budget_check)
                # Trigger webhook
                await webhook_manager.trigger_webhook(
                    "budget_alert",
                    {"user_id": user_id, **budget_check},
                    {"user_id": user_id}
                )
        
        # Handle template if provided
        if request.template_id:
            try:
                template_vars = request.template_variables or {}
                final_query = template_manager.render_template(request.template_id, template_vars)
                logger.info("Template rendered", template_id=request.template_id)
            except Exception as e:
                logger.warning("Template rendering failed", error=str(e))
                # Fallback to original query
        
        # Step 1: Check semantic cache
        cached_response = semantic_cache.get(final_query)
        if cached_response:
            logger.info("Cache hit", model=cached_response.model)
            record_cache_hit("semantic" if cached_response.cached else "exact")
            decision = router.route(request)
            
            # Record metrics
            record_request("POST", "/v1/chat/completions", 200, time.time() - start_time)
            
            return GatewayResponse(
                response=cached_response.content,
                router_decision=decision,
                llm_response=cached_response,
                metadata={"cached": True}
            )
        
        record_cache_miss()
        
        # Step 2: Analyze complexity
        decision = router.route(request)
        record_complexity_score(
            decision.complexity_analysis.level.value,
            decision.complexity_analysis.score
        )
        
        logger.info(
            "Routing decision",
            model=decision.selected_model,
            provider=decision.provider.value,
            complexity=decision.complexity_analysis.level.value,
            score=decision.complexity_analysis.score
        )
        
        # Step 2.5: Try adaptive routing if enabled
        if adaptive_router.should_override_default_router(decision.complexity_analysis.level):
            adaptive_result = adaptive_router.get_best_model_for_complexity(
                decision.complexity_analysis.level
            )
            if adaptive_result:
                provider, model = adaptive_result
                decision.provider = provider
                decision.selected_model = model
                logger.info("Adaptive routing override", model=model, provider=provider.value)
        
        # Step 3: Handle streaming if requested
        if request.stream:
            provider_instance = provider_registry.get_provider(decision.provider)
            if not provider_instance:
                raise HTTPException(
                    status_code=503,
                    detail=f"Provider {decision.provider.value} not available"
                )
            
            stream_gen = stream_llm_response(
                provider_instance,
                final_query,
                decision.selected_model,
                request.max_tokens,
                request.temperature
            )
            return create_streaming_response(stream_gen)
        
        # Step 4: Get provider and generate response with retry
        provider_instance = provider_registry.get_provider(decision.provider)
        if not provider_instance:
            raise HTTPException(
                status_code=503,
                detail=f"Provider {decision.provider.value} not available"
            )
        
        # Step 5: Generate with retry and fallback
        response = None
        last_error = None
        
        # Try primary model with retry
        retry_config = PROVIDER_RETRY_CONFIGS.get(decision.provider.value, PROVIDER_RETRY_CONFIGS["default"])
        
        try:
            async def generate_with_retry():
                return await provider_instance.generate(
                    prompt=final_query,
                    model=decision.selected_model,
                    max_tokens=request.max_tokens,
                    temperature=request.temperature
                )
            
            response = await retry_with_backoff(generate_with_retry, retry_config)
            
        except Exception as e:
            last_error = e
            logger.warning("Primary model failed", error=str(e), model=decision.selected_model)
            
            # Try fallback models
            for fallback in decision.fallback_models:
                try:
                    provider_str, model = fallback.split(":", 1)
                    fallback_provider = provider_registry.get_provider(ModelProvider(provider_str))
                    if fallback_provider:
                        async def generate_fallback():
                            return await fallback_provider.generate(
                                prompt=final_query,
                                model=model,
                                max_tokens=request.max_tokens,
                                temperature=request.temperature
                            )
                        
                        response = await retry_with_backoff(generate_fallback, retry_config)
                        logger.info("Fallback succeeded", model=model)
                        break
                except Exception as fallback_error:
                    logger.warning("Fallback failed", error=str(fallback_error), model=fallback)
                    continue
        
        if not response:
            record_request("POST", "/v1/chat/completions", 503, time.time() - start_time)
            raise HTTPException(
                status_code=503,
                detail=f"All models failed. Last error: {str(last_error)}"
            )
        
        # Step 6: Quality scoring
        quality_scores = quality_scorer.score_response(final_query, response.content)
        should_retry = quality_scorer.should_retry(quality_scores["overall_score"])
        
        # Retry with better model if quality is low
        if should_retry and decision.complexity_analysis.level.value != "complex":
            logger.info("Low quality detected, retrying with better model", score=quality_scores["overall_score"])
            # Try a more powerful model
            try:
                better_provider = ModelProvider.OPENAI
                better_model = "gpt-4o"
                better_provider_instance = provider_registry.get_provider(better_provider)
                if better_provider_instance:
                    better_response = await better_provider_instance.generate(
                        prompt=final_query,
                        model=better_model,
                        max_tokens=request.max_tokens,
                        temperature=request.temperature
                    )
                    better_quality = quality_scorer.score_response(final_query, better_response.content)
                    if better_quality["overall_score"] > quality_scores["overall_score"]:
                        response = better_response
                        quality_scores = better_quality
                        logger.info("Better quality achieved with retry")
            except Exception as e:
                logger.warning("Quality retry failed", error=str(e))
        
        # Step 7: Save to database
        request_id = db.save_request({
            'query': final_query,
            'user_id': user_id,
            'complexity_score': decision.complexity_analysis.score,
            'complexity_level': decision.complexity_analysis.level.value,
            'selected_model': decision.selected_model,
            'selected_provider': decision.provider.value,
            'actual_model': response.model,
            'actual_provider': response.provider.value,
            'tokens_used': response.tokens_used,
            'cost': response.cost or 0.0,
            'latency_ms': response.latency_ms,
            'cached': False,
            'fallback_used': response.model != decision.selected_model
        })
        
        # Update model performance
        db.update_model_performance(
            response.model,
            response.provider.value,
            decision.complexity_analysis.level.value,
            True,  # success
            response.latency_ms,
            response.cost or 0.0,
            quality_scores["overall_score"]
        )
        
        # Step 8: Cache the response
        semantic_cache.set(final_query, response)
        
        # Step 9: Track costs (in-memory and database)
        cost_tracker.track(response)
        if user_id:
            cost_optimizer.record_spend(user_id, response.cost or 0.0)
        
        # Step 10: Shadow testing (async, non-blocking) - NOW WITH REAL COMPARISON
        if shadow_tester.enabled:
            background_tasks.add_task(
                shadow_tester.shadow_test,
                request,
                response,
                decision,
                request_id
            )
        
        # Record metrics
        record_llm_request(
            response.provider.value,
            response.model,
            decision.complexity_analysis.level.value,
            True,
            response.latency_ms / 1000.0,
            response.tokens_used or 0,
            response.tokens_used or 0,
            response.cost or 0.0
        )
        record_request("POST", "/v1/chat/completions", 200, time.time() - start_time)
        
        # Post-processing if requested
        final_response = response.content
        if request.post_process:
            processed = post_processor.process(response.content, request.post_process)
            final_response = processed["processed_response"]
        
        return GatewayResponse(
            response=final_response,
            router_decision=decision,
            llm_response=response,
            metadata={
                "cached": False,
                "fallback_used": response.model != decision.selected_model,
                "quality_score": quality_scores["overall_score"],
                "request_id": request_id,
                "post_processed": request.post_process is not None
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        record_request("POST", "/v1/chat/completions", 500, time.time() - start_time)
        logger.error("Request failed", error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/v1/stats", response_model=CostStats)
async def get_stats():
    """Get cost and usage statistics."""
    return cost_tracker.get_stats()


@app.get("/v1/providers")
async def list_providers():
    """List all available providers and models."""
    providers = {}
    for provider_type, provider_instance in provider_registry.get_all_providers().items():
        providers[provider_type.value] = {
            "available": provider_instance.is_circuit_open(),
            "failure_count": provider_instance.failure_count,
        }
    return {"providers": providers}


@app.post("/v1/cache/clear")
async def clear_cache():
    """Clear semantic cache."""
    semantic_cache.clear()
    return {"status": "cache cleared"}


@app.post("/v1/cost/reset")
async def reset_costs():
    """Reset cost tracking."""
    cost_tracker.reset()
    return {"status": "costs reset"}


@app.get("/v1/shadow/stats")
async def get_shadow_stats():
    """Get shadow testing statistics."""
    return shadow_tester.get_stats()


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    return get_metrics_response()


@app.post("/v1/api-keys")
async def create_api_key(user_id: Optional[str] = None):
    """Create a new API key."""
    api_key = api_key_manager.generate_api_key(user_id)
    return {"api_key": api_key, "message": "Store this key securely, it won't be shown again"}


@app.get("/v1/templates")
async def list_templates():
    """List all prompt templates."""
    return {"templates": template_manager.list_templates()}


@app.post("/v1/templates")
async def create_template(
    template_id: str,
    template_text: str,
    name: Optional[str] = None,
    description: Optional[str] = None
):
    """Create a new prompt template."""
    template_id = template_manager.create_template(
        template_id, template_text, name, description
    )
    return {"template_id": template_id, "status": "created"}


@app.get("/v1/templates/{template_id}")
async def get_template(template_id: str):
    """Get a template by ID."""
    template = template_manager.get_template(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template


@app.post("/v1/budgets")
async def create_budget(
    user_id: str,
    budget_amount: float,
    period: str = "monthly",
    alert_threshold: float = 0.8
):
    """Create a budget for a user."""
    budget_id = cost_optimizer.create_budget(user_id, budget_amount, period, alert_threshold)
    return {"budget_id": budget_id, "status": "created"}


@app.get("/v1/budgets/{user_id}")
async def get_budget(user_id: str):
    """Get budget status for a user."""
    status = cost_optimizer.get_budget_status(user_id)
    if not status:
        raise HTTPException(status_code=404, detail="No budget found")
    return status


@app.get("/v1/performance")
async def get_performance(complexity_level: Optional[str] = None):
    """Get model performance metrics."""
    return {"performance": db.get_model_performance(complexity_level)}


@app.get("/v1/adaptive-routing/{complexity_level}")
async def get_adaptive_routing(complexity_level: str):
    """Get adaptive routing recommendation."""
    from models import ComplexityLevel
    try:
        level = ComplexityLevel(complexity_level)
        return adaptive_router.get_routing_recommendation(level)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid complexity level")


@app.post("/v1/chat/completions/ensemble")
async def ensemble_chat(
    request: PromptRequest,
    models: List[str],
    voting_strategy: str = "quality"
):
    """Multi-model ensemble endpoint."""
    model_tuples = []
    for model_str in models:
        if ":" in model_str:
            provider_str, model_name = model_str.split(":", 1)
            try:
                provider = ModelProvider(provider_str.lower())
                model_tuples.append((provider, model_name))
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid provider: {provider_str}")
        else:
            raise HTTPException(status_code=400, detail="Models must be in format 'provider:model'")
    
    if len(model_tuples) < 2:
        raise HTTPException(status_code=400, detail="At least 2 models required for ensemble")
    
    result = await ensemble_voter.generate_ensemble(
        prompt=request.query,
        models=model_tuples,
        max_tokens=request.max_tokens,
        temperature=request.temperature,
        voting_strategy=voting_strategy
    )
    
    return result


@app.post("/v1/workflows/execute")
async def execute_workflow(
    steps: List[Dict],
    initial_input: str,
    variables: Optional[Dict] = None
):
    """Execute a workflow."""
    result = await workflow_executor.execute_workflow(steps, initial_input, variables)
    return result


@app.post("/v1/batch/completions")
async def batch_completions(
    requests: List[Dict],
    parallel: bool = True,
    max_concurrent: int = 10
):
    """Process multiple requests in batch."""
    result = await batch_processor.process_batch(requests, parallel, max_concurrent)
    return result


@app.post("/v1/webhooks")
async def register_webhook(
    url: str,
    events: List[str],
    filters: Optional[Dict] = None
):
    """Register a webhook."""
    webhook_id = webhook_manager.register_webhook(url, events, filters)
    return {"webhook_id": webhook_id, "status": "registered"}


@app.get("/v1/forecast")
async def get_forecast(
    user_id: Optional[str] = None,
    days_ahead: int = 30
):
    """Get cost forecast."""
    forecast = cost_forecaster.forecast(user_id, days_ahead)
    return forecast


@app.get("/v1/anomalies")
async def get_anomalies(days: int = 7):
    """Get cost anomalies."""
    anomalies = cost_forecaster.detect_anomalies(days)
    return {"anomalies": anomalies}


@app.get("/v1/requests/recent")
async def get_recent_requests(limit: int = 50):
    """Get recent requests for dashboard."""
    with db._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                id, query, user_id, complexity_level, selected_model,
                actual_model, actual_provider, cost, latency_ms, cached,
                created_at
            FROM requests
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,))
        
        rows = cursor.fetchall()
        requests = []
        for row in rows:
            requests.append({
                "id": row["id"],
                "query": row["query"][:100] + "..." if len(row["query"]) > 100 else row["query"],
                "user_id": row["user_id"],
                "complexity_level": row["complexity_level"],
                "model": row["actual_model"],
                "provider": row["actual_provider"],
                "cost": row["cost"] or 0.0,
                "latency_ms": row["latency_ms"],
                "cached": bool(row["cached"]),
                "created_at": row["created_at"]
            })
        
        return {"requests": requests}


@app.get("/v1/metrics/cache")
async def get_cache_metrics():
    """Get cache metrics."""
    # This would integrate with Prometheus metrics
    # For now, return basic info
    return {
        "cache_enabled": semantic_cache.cache_enabled,
        "redis_connected": semantic_cache.redis_client is not None,
        "qdrant_connected": semantic_cache.qdrant_client is not None
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_config=None
    )

