"""Multi-Model Ensemble (Voting System)."""
import asyncio
from typing import List, Dict, Optional
import structlog

from models import LLMResponse, ModelProvider
from providers import provider_registry
from quality_scorer import quality_scorer

logger = structlog.get_logger()


class EnsembleVoter:
    """Votes on best response from multiple models."""
    
    def __init__(self):
        self.logger = logger.bind(component="ensemble")
    
    async def generate_ensemble(
        self,
        prompt: str,
        models: List[tuple[ModelProvider, str]],
        max_tokens: Optional[int] = 1000,
        temperature: Optional[float] = 0.7,
        voting_strategy: str = "quality"  # "quality", "majority", "average"
    ) -> Dict:
        """
        Generate responses from multiple models and vote on best.
        
        Args:
            prompt: User prompt
            models: List of (provider, model) tuples
            max_tokens: Max tokens per response
            temperature: Sampling temperature
            voting_strategy: How to select winner
            
        Returns:
            {
                "response": str,
                "winning_model": str,
                "winning_provider": str,
                "all_responses": List[LLMResponse],
                "scores": Dict[str, float],
                "consensus_score": float
            }
        """
        self.logger.info("Starting ensemble", models=[f"{p.value}:{m}" for p, m in models])
        
        # Generate responses in parallel
        tasks = []
        for provider, model in models:
            provider_instance = provider_registry.get_provider(provider)
            if provider_instance:
                task = provider_instance.generate(
                    prompt=prompt,
                    model=model,
                    max_tokens=max_tokens,
                    temperature=temperature
                )
                tasks.append((provider, model, task))
        
        # Wait for all responses
        responses = []
        for provider, model, task in tasks:
            try:
                response = await task
                responses.append((provider, model, response))
            except Exception as e:
                self.logger.warning("Ensemble model failed", provider=provider.value, model=model, error=str(e))
        
        if not responses:
            raise Exception("All ensemble models failed")
        
        # Score each response
        scored_responses = []
        for provider, model, response in responses:
            quality_scores = quality_scorer.score_response(prompt, response.content)
            score = quality_scores["overall_score"]
            
            scored_responses.append({
                "provider": provider,
                "model": model,
                "response": response,
                "score": score,
                "quality_scores": quality_scores
            })
        
        # Select winner based on strategy
        if voting_strategy == "quality":
            winner = max(scored_responses, key=lambda x: x["score"])
        elif voting_strategy == "majority":
            # Compare semantic similarity - most similar to others wins
            winner = self._majority_vote(scored_responses)
        else:  # average
            # Average of all responses (simplified)
            winner = max(scored_responses, key=lambda x: x["score"])
        
        # Calculate consensus score
        consensus_score = sum(r["score"] for r in scored_responses) / len(scored_responses)
        
        self.logger.info(
            "Ensemble complete",
            winner=f"{winner['provider'].value}:{winner['model']}",
            score=winner["score"],
            consensus=consensus_score
        )
        
        return {
            "response": winner["response"].content,
            "winning_model": winner["model"],
            "winning_provider": winner["provider"].value,
            "all_responses": [r["response"] for r in scored_responses],
            "scores": {f"{r['provider'].value}:{r['model']}": r["score"] for r in scored_responses},
            "consensus_score": consensus_score,
            "total_cost": sum(r["response"].cost or 0.0 for r in scored_responses),
            "total_latency_ms": max(r["response"].latency_ms for r in scored_responses)
        }
    
    def _majority_vote(self, scored_responses: List[Dict]) -> Dict:
        """Vote by semantic similarity - response most similar to others wins."""
        if len(scored_responses) == 1:
            return scored_responses[0]
        
        # Calculate similarity matrix
        similarities = {}
        for i, resp1 in enumerate(scored_responses):
            for j, resp2 in enumerate(scored_responses):
                if i != j:
                    sim = quality_scorer.score_response(
                        resp1["response"].content,
                        resp2["response"].content
                    ).get("similarity", 0.0) or 0.0
                    
                    key = f"{i}_{j}"
                    similarities[key] = sim
        
        # Find response with highest average similarity to others
        avg_similarities = {}
        for i, resp in enumerate(scored_responses):
            similarities_to_others = [
                similarities.get(f"{i}_{j}", 0.0) or similarities.get(f"{j}_{i}", 0.0) or 0.0
                for j in range(len(scored_responses)) if i != j
            ]
            avg_similarities[i] = sum(similarities_to_others) / len(similarities_to_others) if similarities_to_others else 0.0
        
        winner_idx = max(avg_similarities.items(), key=lambda x: x[1])[0]
        return scored_responses[winner_idx]


# Global ensemble voter
ensemble_voter = EnsembleVoter()

