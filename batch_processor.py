"""Batch Processing API."""
import asyncio
from typing import List, Dict, Optional
import structlog

from models import PromptRequest
from router import router
from providers import provider_registry

logger = structlog.get_logger()


class BatchProcessor:
    """Processes multiple requests in batch."""
    
    def __init__(self):
        self.logger = logger.bind(component="batch_processor")
    
    async def process_batch(
        self,
        requests: List[Dict],
        parallel: bool = True,
        max_concurrent: int = 10
    ) -> Dict:
        """
        Process multiple requests in batch.
        
        Args:
            requests: List of request dictionaries
            parallel: Whether to process in parallel
            max_concurrent: Max concurrent requests if parallel
            
        Returns:
            {
                "results": List[Dict],
                "total_processed": int,
                "total_succeeded": int,
                "total_failed": int,
                "total_cost": float,
                "total_latency_ms": float
            }
        """
        self.logger.info("Processing batch", count=len(requests), parallel=parallel)
        
        if parallel:
            return await self._process_parallel(requests, max_concurrent)
        else:
            return await self._process_sequential(requests)
    
    async def _process_parallel(
        self,
        requests: List[Dict],
        max_concurrent: int
    ) -> Dict:
        """Process requests in parallel with concurrency limit."""
        semaphore = asyncio.Semaphore(max_concurrent)
        results = []
        total_cost = 0.0
        total_latency = 0.0
        
        async def process_one(req_dict: Dict):
            async with semaphore:
                return await self._process_single_request(req_dict)
        
        tasks = [process_one(req) for req in requests]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        succeeded = 0
        failed = 0
        
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                failed += 1
                processed_results.append({
                    "index": i,
                    "success": False,
                    "error": str(result)
                })
            else:
                succeeded += 1
                processed_results.append({
                    "index": i,
                    "success": True,
                    **result
                })
                total_cost += result.get("cost", 0.0)
                total_latency += result.get("latency_ms", 0.0)
        
        return {
            "results": processed_results,
            "total_processed": len(requests),
            "total_succeeded": succeeded,
            "total_failed": failed,
            "total_cost": total_cost,
            "total_latency_ms": total_latency
        }
    
    async def _process_sequential(self, requests: List[Dict]) -> Dict:
        """Process requests sequentially."""
        results = []
        total_cost = 0.0
        total_latency = 0.0
        succeeded = 0
        failed = 0
        
        for i, req_dict in enumerate(requests):
            try:
                result = await self._process_single_request(req_dict)
                results.append({
                    "index": i,
                    "success": True,
                    **result
                })
                succeeded += 1
                total_cost += result.get("cost", 0.0)
                total_latency += result.get("latency_ms", 0.0)
            except Exception as e:
                results.append({
                    "index": i,
                    "success": False,
                    "error": str(e)
                })
                failed += 1
        
        return {
            "results": results,
            "total_processed": len(requests),
            "total_succeeded": succeeded,
            "total_failed": failed,
            "total_cost": total_cost,
            "total_latency_ms": total_latency
        }
    
    async def _process_single_request(self, req_dict: Dict) -> Dict:
        """Process a single request."""
        request = PromptRequest(**req_dict)
        
        # Route
        decision = router.route(request)
        
        # Get provider
        provider_instance = provider_registry.get_provider(decision.provider)
        if not provider_instance:
            raise Exception(f"Provider {decision.provider.value} not available")
        
        # Generate
        response = await provider_instance.generate(
            prompt=request.query,
            model=decision.selected_model,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )
        
        return {
            "query": request.query,
            "response": response.content,
            "model": response.model,
            "provider": response.provider.value,
            "cost": response.cost or 0.0,
            "latency_ms": response.latency_ms,
            "tokens_used": response.tokens_used
        }


# Global batch processor
batch_processor = BatchProcessor()

