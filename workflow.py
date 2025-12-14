"""Workflow Orchestration."""
from typing import List, Dict, Optional, Any
from enum import Enum
import structlog
import asyncio

from models import PromptRequest, LLMResponse, ModelProvider
from providers import provider_registry
from quality_scorer import quality_scorer
from router import router

logger = structlog.get_logger()


class WorkflowStep:
    """A single step in a workflow."""
    
    def __init__(
        self,
        step_id: int,
        action: str,
        query_template: str,
        model: Optional[str] = None,
        provider: Optional[ModelProvider] = None,
        condition: Optional[str] = None,
        max_tokens: Optional[int] = 1000,
        temperature: Optional[float] = 0.7
    ):
        self.step_id = step_id
        self.action = action
        self.query_template = query_template
        self.model = model
        self.provider = provider
        self.condition = condition
        self.max_tokens = max_tokens
        self.temperature = temperature


class WorkflowExecutor:
    """Executes multi-step workflows."""
    
    def __init__(self):
        self.logger = logger.bind(component="workflow")
    
    async def execute_workflow(
        self,
        steps: List[Dict],
        initial_input: str,
        variables: Optional[Dict[str, Any]] = None
    ) -> Dict:
        """
        Execute a workflow with multiple steps.
        
        Args:
            steps: List of step definitions
            initial_input: Initial input/query
            variables: Additional variables for template rendering
            
        Returns:
            {
                "final_output": str,
                "steps": List[Dict],
                "total_cost": float,
                "total_latency_ms": float
            }
        """
        self.logger.info("Executing workflow", steps=len(steps))
        
        step_outputs = {}
        step_results = []
        total_cost = 0.0
        total_latency = 0.0
        
        variables = variables or {}
        variables["initial_input"] = initial_input
        
        for step_def in steps:
            step_id = step_def.get("step", len(step_results) + 1)
            action = step_def.get("action", "generate")
            query_template = step_def.get("query", step_def.get("input", ""))
            
            # Check condition
            condition = step_def.get("condition")
            if condition:
                if not self._evaluate_condition(condition, step_outputs):
                    self.logger.info("Step skipped due to condition", step=step_id)
                    continue
            
            # Render template
            query = self._render_template(query_template, step_outputs, variables)
            
            # Get model/provider
            model = step_def.get("model")
            provider_str = step_def.get("provider")
            provider = ModelProvider(provider_str) if provider_str else None
            
            if not provider or not model:
                # Use router to decide
                request = PromptRequest(query=query)
                decision = router.route(request)
                provider = decision.provider
                model = decision.selected_model
            
            # Execute step
            try:
                provider_instance = provider_registry.get_provider(provider)
                if not provider_instance:
                    raise Exception(f"Provider {provider.value} not available")
                
                response = await provider_instance.generate(
                    prompt=query,
                    model=model,
                    max_tokens=step_def.get("max_tokens", 1000),
                    temperature=step_def.get("temperature", 0.7)
                )
                
                step_outputs[f"step{step_id}"] = response.content
                step_outputs[f"step{step_id}_quality"] = quality_scorer.score_response(query, response.content)["overall_score"]
                
                step_results.append({
                    "step": step_id,
                    "action": action,
                    "query": query,
                    "model": model,
                    "provider": provider.value,
                    "output": response.content,
                    "quality_score": step_outputs[f"step{step_id}_quality"],
                    "cost": response.cost or 0.0,
                    "latency_ms": response.latency_ms
                })
                
                total_cost += response.cost or 0.0
                total_latency += response.latency_ms
                
            except Exception as e:
                self.logger.error("Workflow step failed", step=step_id, error=str(e))
                step_results.append({
                    "step": step_id,
                    "error": str(e),
                    "failed": True
                })
                # Decide whether to continue or abort
                if step_def.get("required", True):
                    raise
        
        final_output = step_outputs.get(f"step{len(steps)}", step_outputs.get(f"step{len(step_results)}", ""))
        
        return {
            "final_output": final_output,
            "steps": step_results,
            "total_cost": total_cost,
            "total_latency_ms": total_latency,
            "step_outputs": step_outputs
        }
    
    def _render_template(self, template: str, step_outputs: Dict, variables: Dict) -> str:
        """Render template with step outputs and variables."""
        result = template
        
        # Replace step outputs
        for key, value in step_outputs.items():
            if isinstance(value, str):
                result = result.replace(f"{{{key}}}", value)
        
        # Replace variables
        for key, value in variables.items():
            if isinstance(value, str):
                result = result.replace(f"{{{key}}}", value)
        
        return result
    
    def _evaluate_condition(self, condition: str, step_outputs: Dict) -> bool:
        """Evaluate a condition string."""
        try:
            # Simple condition evaluation
            # Format: "if step1.quality > 0.8"
            if condition.startswith("if "):
                condition = condition[3:]
            
            # Replace step references
            for key, value in step_outputs.items():
                if isinstance(value, (int, float)):
                    condition = condition.replace(f"{key}", str(value))
            
            # Evaluate
            return eval(condition)
        except Exception as e:
            self.logger.warning("Condition evaluation failed", condition=condition, error=str(e))
            return True  # Default to executing step


# Global executor
workflow_executor = WorkflowExecutor()

