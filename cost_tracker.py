"""Cost Tracking for LLM Gateway."""
from typing import Dict, Optional
from collections import defaultdict
import structlog

from models import LLMResponse, CostStats
from config import settings

logger = structlog.get_logger()


class CostTracker:
    """Track costs across all LLM providers."""
    
    def __init__(self):
        self.logger = logger.bind(component="cost_tracker")
        self.enabled = settings.track_costs
        self.total_requests = 0
        self.total_tokens = 0
        self.total_cost = 0.0
        self.cost_by_provider: Dict[str, float] = defaultdict(float)
        self.cost_by_model: Dict[str, float] = defaultdict(float)
        self.request_count_by_model: Dict[str, int] = defaultdict(int)
        
        # GPT-4 pricing for comparison (worst case)
        self.gpt4_pricing = {"input": 0.01, "output": 0.03}
    
    def track(self, response: LLMResponse):
        """Track a response's cost."""
        if not self.enabled:
            return
        
        self.total_requests += 1
        
        if response.tokens_used:
            self.total_tokens += response.tokens_used
        
        if response.cost is not None:
            self.total_cost += response.cost
            self.cost_by_provider[response.provider.value] += response.cost
            self.cost_by_model[response.model] += response.cost
        
        self.request_count_by_model[response.model] += 1
    
    def calculate_cost_if_all_gpt4(self) -> float:
        """Calculate what the cost would be if all requests used GPT-4."""
        if not self.total_tokens:
            return 0.0
        
        # Assume 1:2 input/output ratio
        estimated_input_tokens = self.total_tokens // 3
        estimated_output_tokens = self.total_tokens - estimated_input_tokens
        
        return (
            estimated_input_tokens * self.gpt4_pricing["input"] / 1000 +
            estimated_output_tokens * self.gpt4_pricing["output"] / 1000
        )
    
    def get_stats(self) -> CostStats:
        """Get cost statistics."""
        cost_if_all_gpt4 = self.calculate_cost_if_all_gpt4()
        savings = 0.0
        savings_percentage = 0.0
        
        if cost_if_all_gpt4 > 0:
            savings = cost_if_all_gpt4 - self.total_cost
            savings_percentage = (savings / cost_if_all_gpt4) * 100
        
        return CostStats(
            total_requests=self.total_requests,
            total_tokens=self.total_tokens,
            total_cost=self.total_cost,
            cost_if_all_gpt4=cost_if_all_gpt4,
            savings_percentage=savings_percentage,
            cost_by_provider=dict(self.cost_by_provider),
            cost_by_model=dict(self.cost_by_model)
        )
    
    def reset(self):
        """Reset all statistics."""
        self.total_requests = 0
        self.total_tokens = 0
        self.total_cost = 0.0
        self.cost_by_provider.clear()
        self.cost_by_model.clear()
        self.request_count_by_model.clear()
        self.logger.info("Cost statistics reset")


# Global cost tracker instance
cost_tracker = CostTracker()

