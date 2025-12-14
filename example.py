"""Example usage of the Intelligent LLM Gateway."""
import asyncio
import httpx
import json


async def test_gateway():
    """Test the gateway with various prompts."""
    base_url = "http://localhost:8000"
    
    test_prompts = [
        {
            "name": "Simple Question",
            "query": "What is the capital of France?",
            "expected_complexity": "simple"
        },
        {
            "name": "Coding Task",
            "query": "Write a Python function to implement quicksort algorithm with error handling",
            "expected_complexity": "complex"
        },
        {
            "name": "Math Problem",
            "query": "Solve the differential equation dy/dx + y = e^x",
            "expected_complexity": "complex"
        },
        {
            "name": "Creative Writing",
            "query": "Write a short poem about the ocean",
            "expected_complexity": "medium"
        },
        {
            "name": "Complex Reasoning",
            "query": "Analyze the ethical implications of AI in healthcare, considering both patient privacy and improved outcomes",
            "expected_complexity": "complex"
        }
    ]
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        print("=" * 80)
        print("Intelligent LLM Gateway - Test Suite")
        print("=" * 80)
        print()
        
        for i, test in enumerate(test_prompts, 1):
            print(f"Test {i}: {test['name']}")
            print(f"Query: {test['query']}")
            print("-" * 80)
            
            try:
                response = await client.post(
                    f"{base_url}/v1/chat/completions",
                    json={
                        "query": test['query'],
                        "max_tokens": 500
                    }
                )
                response.raise_for_status()
                data = response.json()
                
                decision = data['router_decision']
                analysis = decision['complexity_analysis']
                
                print(f"✓ Complexity Level: {analysis['level']}")
                print(f"✓ Score: {analysis['score']:.2f}")
                print(f"✓ Reason: {analysis['reason']}")
                print(f"✓ Selected Model: {decision['selected_model']}")
                print(f"✓ Provider: {decision['provider']}")
                print(f"✓ Estimated Cost: ${decision.get('estimated_cost', 0):.6f}")
                print(f"✓ Analysis Latency: {analysis['latency_ms']:.2f}ms")
                print(f"✓ Response Latency: {data['llm_response']['latency_ms']:.2f}ms")
                print(f"✓ Cached: {data['metadata'].get('cached', False)}")
                print(f"✓ Response Preview: {data['response'][:100]}...")
                print()
                
            except Exception as e:
                print(f"✗ Error: {e}")
                print()
        
        # Get statistics
        print("=" * 80)
        print("Statistics")
        print("=" * 80)
        try:
            stats_response = await client.get(f"{base_url}/v1/stats")
            stats_response.raise_for_status()
            stats = stats_response.json()
            
            print(f"Total Requests: {stats['total_requests']}")
            print(f"Total Tokens: {stats['total_tokens']:,}")
            print(f"Total Cost: ${stats['total_cost']:.2f}")
            print(f"Cost if all GPT-4: ${stats['cost_if_all_gpt4']:.2f}")
            print(f"Savings: {stats['savings_percentage']:.2f}%")
            print()
            print("Cost by Provider:")
            for provider, cost in stats['cost_by_provider'].items():
                print(f"  {provider}: ${cost:.2f}")
            print()
            print("Cost by Model:")
            for model, cost in stats['cost_by_model'].items():
                print(f"  {model}: ${cost:.2f}")
        except Exception as e:
            print(f"Error fetching stats: {e}")


if __name__ == "__main__":
    asyncio.run(test_gateway())

