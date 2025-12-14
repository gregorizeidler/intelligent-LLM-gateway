"""Shadow Testing for A/B evaluation."""
import asyncio
import random
from typing import Optional, Dict, Any
import structlog

from models import PromptRequest, LLMResponse, RouterDecision, ModelProvider
from router import router
from providers import provider_registry
from config import settings
from database import db
from quality_scorer import quality_scorer

logger = structlog.get_logger()


class ShadowTester:
    """Shadow testing for comparing model performance."""
    
    def __init__(self):
        self.logger = logger.bind(component="shadow_testing")
        self.enabled = settings.shadow_testing_enabled
        self.percentage = settings.shadow_testing_percentage / 100.0
        self.results = []  # Store results for analysis
    
    def should_test(self, complexity_level: str) -> bool:
        """Determine if this request should be shadow tested."""
        if not self.enabled:
            return False
        
        # Only test complex queries
        if complexity_level != "complex":
            return False
        
        # Random sampling based on percentage
        return random.random() < self.percentage
    
    async def shadow_test(
        self,
        request: PromptRequest,
        primary_response: LLMResponse,
        primary_decision: RouterDecision,
        request_id: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Run shadow test by sending request to alternative model.
        Now with REAL comparison and persistence.
        
        Args:
            request: Original request
            primary_response: Response from primary model
            primary_decision: Router decision for primary model
            request_id: Database ID of the request
            
        Returns:
            Shadow test result if performed, None otherwise
        """
        if not self.should_test(primary_decision.complexity_analysis.level.value):
            return None
        
        self.logger.info("Running shadow test", primary_model=primary_response.model)
        
        try:
            # Select alternative model (one level up)
            alternative_provider = None
            alternative_model = None
            
            # Try to get a more powerful model
            if primary_decision.complexity_analysis.level.value == "complex":
                # Already using complex model, try a different one
                alternative_provider = ModelProvider.OPENAI
                alternative_model = "gpt-4o"
            elif primary_decision.complexity_analysis.level.value == "medium":
                alternative_provider = ModelProvider.OPENAI
                alternative_model = "gpt-4o"
            else:
                alternative_provider = ModelProvider.OPENAI
                alternative_model = "gpt-3.5-turbo"
            
            # Run shadow request asynchronously (don't block)
            shadow_task = asyncio.create_task(
                self._run_shadow_request_with_comparison(
                    request,
                    primary_response,
                    alternative_provider,
                    alternative_model,
                    request_id
                )
            )
            
            # Store result for later analysis
            result = {
                "primary_model": primary_response.model,
                "primary_provider": primary_response.provider.value,
                "primary_latency": primary_response.latency_ms,
                "primary_cost": primary_response.cost,
                "alternative_model": alternative_model,
                "alternative_provider": alternative_provider.value,
                "shadow_task": shadow_task,
                "request_id": request_id,
            }
            
            self.results.append(result)
            return result
            
        except Exception as e:
            self.logger.error("Shadow test failed", error=str(e))
            return None
    
    async def _run_shadow_request_with_comparison(
        self,
        request: PromptRequest,
        primary_response: LLMResponse,
        provider: ModelProvider,
        model: str,
        request_id: Optional[int]
    ):
        """Run shadow request and compare with primary response."""
        try:
            provider_instance = provider_registry.get_provider(provider)
            if not provider_instance:
                return None
            
            shadow_response = await provider_instance.generate(
                prompt=request.query,
                model=model,
                max_tokens=request.max_tokens,
                temperature=request.temperature
            )
            
            # Compare responses using quality scorer
            quality_scores = quality_scorer.score_response(
                prompt=request.query,
                response=primary_response.content,
                reference_response=shadow_response.content
            )
            
            similarity_score = quality_scores.get("similarity", 0.0)
            quality_score = quality_scores.get("overall_score", 0.5)
            
            # Save to database
            if request_id:
                db.save_shadow_test({
                    "request_id": request_id,
                    "primary_model": primary_response.model,
                    "primary_provider": primary_response.provider.value,
                    "primary_latency_ms": primary_response.latency_ms,
                    "primary_cost": primary_response.cost or 0.0,
                    "primary_content": primary_response.content,
                    "shadow_model": shadow_response.model,
                    "shadow_provider": shadow_response.provider.value,
                    "shadow_latency_ms": shadow_response.latency_ms,
                    "shadow_cost": shadow_response.cost or 0.0,
                    "shadow_content": shadow_response.content,
                    "similarity_score": similarity_score,
                    "quality_score": quality_score,
                })
            
            self.logger.info(
                "Shadow test completed",
                primary_model=primary_response.model,
                shadow_model=model,
                similarity=similarity_score,
                quality=quality_score,
                cost_savings=((shadow_response.cost or 0.0) - (primary_response.cost or 0.0))
            )
            
            return {
                "shadow_response": shadow_response,
                "similarity_score": similarity_score,
                "quality_score": quality_score,
                "cost_difference": (shadow_response.cost or 0.0) - (primary_response.cost or 0.0)
            }
            
        except Exception as e:
            self.logger.error("Shadow request failed", error=str(e), model=model)
            return None
    
    async def _run_shadow_request(
        self,
        request: PromptRequest,
        provider: ModelProvider,
        model: str
    ) -> Optional[LLMResponse]:
        """Run shadow request to alternative model."""
        try:
            provider_instance = provider_registry.get_provider(provider)
            if not provider_instance:
                return None
            
            response = await provider_instance.generate(
                prompt=request.query,
                model=model,
                max_tokens=request.max_tokens,
                temperature=request.temperature
            )
            
            return response
        except Exception as e:
            self.logger.error("Shadow request failed", error=str(e), model=model)
            return None
    
    async def get_shadow_result(self, shadow_task: asyncio.Task) -> Optional[LLMResponse]:
        """Get result from shadow task."""
        try:
            return await shadow_task
        except Exception as e:
            self.logger.error("Failed to get shadow result", error=str(e))
            return None
    
    def get_stats(self) -> Dict[str, Any]:
        """Get shadow testing statistics from database."""
        try:
            with db._get_connection() as conn:
                cursor = conn.cursor()
                
                # Get total tests
                cursor.execute("SELECT COUNT(*) as total FROM shadow_tests")
                total = cursor.fetchone()['total']
                
                # Get average metrics
                cursor.execute("""
                    SELECT 
                        AVG(primary_latency_ms) as avg_primary_latency,
                        AVG(shadow_latency_ms) as avg_shadow_latency,
                        AVG(primary_cost) as avg_primary_cost,
                        AVG(shadow_cost) as avg_shadow_cost,
                        AVG(similarity_score) as avg_similarity,
                        AVG(quality_score) as avg_quality
                    FROM shadow_tests
                """)
                
                metrics = cursor.fetchone()
                
                # Get cost savings
                cursor.execute("""
                    SELECT SUM(shadow_cost - primary_cost) as total_savings
                    FROM shadow_tests
                    WHERE shadow_cost > primary_cost
                """)
                
                savings = cursor.fetchone()['total_savings'] or 0.0
                
                return {
                    "total_tests": total,
                    "completed_tests": total,
                    "average_primary_latency": metrics['avg_primary_latency'] or 0,
                    "average_shadow_latency": metrics['avg_shadow_latency'] or 0,
                    "average_primary_cost": metrics['avg_primary_cost'] or 0,
                    "average_shadow_cost": metrics['avg_shadow_cost'] or 0,
                    "average_similarity": metrics['avg_similarity'] or 0,
                    "average_quality": metrics['avg_quality'] or 0,
                    "estimated_savings": savings,
                }
        except Exception as e:
            self.logger.error("Failed to get shadow stats", error=str(e))
            return {
                "total_tests": len(self.results),
                "completed_tests": 0,
                "error": str(e)
            }


# Global shadow tester instance
shadow_tester = ShadowTester()

