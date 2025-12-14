"""Adaptive routing that learns from history."""
from typing import Optional, Dict, List
import structlog

from models import ComplexityLevel, ModelProvider
from database import db
from router import router

logger = structlog.get_logger()


class AdaptiveRouter:
    """Adaptive router that learns from performance history."""
    
    def __init__(self):
        self.logger = logger.bind(component="adaptive_router")
    
    def get_best_model_for_complexity(
        self,
        complexity_level: ComplexityLevel,
        user_preference: Optional[str] = None
    ) -> Optional[tuple[ModelProvider, str]]:
        """
        Get best model for complexity level based on historical performance.
        
        Returns:
            (provider, model) tuple or None
        """
        # Get performance metrics from database
        performance_data = db.get_model_performance(complexity_level.value)
        
        if not performance_data:
            # Fallback to default router
            return None
        
        # Filter by complexity level and calculate score
        scored_models = []
        
        for perf in performance_data:
            if perf['complexity_level'] != complexity_level.value:
                continue
            
            # Calculate composite score
            # Higher quality, lower cost, higher success rate = better
            success_rate = (
                perf['success_count'] / perf['total_requests']
                if perf['total_requests'] > 0 else 0
            )
            
            quality_score = perf.get('quality_score', 0.5) or 0.5
            avg_cost = perf.get('avg_cost', 0.0) or 0.0
            avg_latency = perf.get('avg_latency_ms', 1000.0) or 1000.0
            
            # Composite score (higher is better)
            # Weight: quality 40%, success rate 30%, cost efficiency 20%, latency 10%
            cost_efficiency = 1.0 / (avg_cost + 0.001)  # Avoid division by zero
            latency_score = 1.0 / (avg_latency / 1000.0 + 0.001)
            
            composite_score = (
                quality_score * 0.4 +
                success_rate * 0.3 +
                min(cost_efficiency / 1000.0, 1.0) * 0.2 +
                min(latency_score, 1.0) * 0.1
            )
            
            scored_models.append({
                "provider": ModelProvider(perf['provider']),
                "model": perf['model'],
                "score": composite_score,
                "quality": quality_score,
                "success_rate": success_rate,
                "cost": avg_cost,
                "latency": avg_latency
            })
        
        if not scored_models:
            return None
        
        # Sort by score (descending)
        scored_models.sort(key=lambda x: x['score'], reverse=True)
        
        best = scored_models[0]
        self.logger.info(
            "Adaptive routing decision",
            complexity=complexity_level.value,
            selected_model=best['model'],
            score=best['score']
        )
        
        return (best['provider'], best['model'])
    
    def should_override_default_router(
        self,
        complexity_level: ComplexityLevel
    ) -> bool:
        """Determine if adaptive routing should override default."""
        # Only override if we have enough data (at least 10 requests per model)
        performance_data = db.get_model_performance(complexity_level.value)
        
        if not performance_data:
            return False
        
        # Check if we have sufficient data
        total_requests = sum(p.get('total_requests', 0) for p in performance_data)
        
        return total_requests >= 50  # Need at least 50 requests to learn
    
    def get_routing_recommendation(
        self,
        complexity_level: ComplexityLevel
    ) -> Dict:
        """Get routing recommendation with reasoning."""
        performance_data = db.get_model_performance(complexity_level.value)
        
        if not performance_data:
            return {
                "use_adaptive": False,
                "reason": "Insufficient data"
            }
        
        best_model = self.get_best_model_for_complexity(complexity_level)
        
        if not best_model:
            return {
                "use_adaptive": False,
                "reason": "No suitable models found"
            }
        
        provider, model = best_model
        
        return {
            "use_adaptive": True,
            "recommended_provider": provider.value,
            "recommended_model": model,
            "reason": "Based on historical performance",
            "data_points": sum(p.get('total_requests', 0) for p in performance_data)
        }


# Global adaptive router
adaptive_router = AdaptiveRouter()

