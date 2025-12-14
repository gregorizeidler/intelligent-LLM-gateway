"""Streaming support with Server-Sent Events."""
from fastapi.responses import StreamingResponse
from typing import AsyncGenerator, Optional
import json
import structlog

logger = structlog.get_logger()


async def stream_llm_response(
    provider_instance,
    prompt: str,
    model: str,
    max_tokens: Optional[int] = 1000,
    temperature: Optional[float] = 0.7,
    **kwargs
) -> AsyncGenerator[str, None]:
    """
    Stream LLM response token by token.
    
    Note: This is a simplified implementation. Real implementation
    would depend on provider-specific streaming APIs.
    """
    try:
        # For OpenAI
        if hasattr(provider_instance, 'client') and hasattr(provider_instance.client, 'chat'):
            stream = provider_instance.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=temperature,
                stream=True,
                **kwargs
            )
            
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield f"data: {json.dumps({'content': chunk.choices[0].delta.content})}\n\n"
            
            yield "data: [DONE]\n\n"
        
        # For other providers, fallback to non-streaming
        else:
            response = await provider_instance.generate(
                prompt=prompt,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
            )
            
            # Simulate streaming by chunking response
            words = response.content.split()
            for i, word in enumerate(words):
                chunk = word + (" " if i < len(words) - 1 else "")
                yield f"data: {json.dumps({'content': chunk})}\n\n"
            
            yield "data: [DONE]\n\n"
            
    except Exception as e:
        logger.error("Streaming failed", error=str(e))
        yield f"data: {json.dumps({'error': str(e)})}\n\n"


def create_streaming_response(stream_generator: AsyncGenerator[str, None]):
    """Create a StreamingResponse for SSE."""
    return StreamingResponse(
        stream_generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

