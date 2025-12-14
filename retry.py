"""Retry logic with exponential backoff."""
import asyncio
import time
from typing import Callable, Optional, TypeVar, Any
from enum import Enum
import structlog

logger = structlog.get_logger()

T = TypeVar('T')


class RetryStrategy(str, Enum):
    """Retry strategies."""
    EXPONENTIAL = "exponential"
    LINEAR = "linear"
    FIXED = "fixed"


class RetryConfig:
    """Configuration for retry logic."""
    
    def __init__(
        self,
        max_retries: int = 3,
        initial_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        strategy: RetryStrategy = RetryStrategy.EXPONENTIAL,
        retryable_exceptions: tuple = (Exception,)
    ):
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.strategy = strategy
        self.retryable_exceptions = retryable_exceptions


async def retry_with_backoff(
    func: Callable[..., T],
    config: Optional[RetryConfig] = None,
    *args,
    **kwargs
) -> T:
    """
    Retry a function with exponential backoff.
    
    Args:
        func: Async function to retry
        config: Retry configuration
        *args, **kwargs: Arguments to pass to func
        
    Returns:
        Result from func
        
    Raises:
        Last exception if all retries fail
    """
    if config is None:
        config = RetryConfig()
    
    last_exception = None
    
    for attempt in range(config.max_retries + 1):
        try:
            if asyncio.iscoroutinefunction(func):
                return await func(*args, **kwargs)
            else:
                return func(*args, **kwargs)
        except config.retryable_exceptions as e:
            last_exception = e
            
            if attempt < config.max_retries:
                delay = _calculate_delay(attempt, config)
                logger.warning(
                    "Retry attempt",
                    attempt=attempt + 1,
                    max_retries=config.max_retries,
                    delay=delay,
                    error=str(e)
                )
                await asyncio.sleep(delay)
            else:
                logger.error(
                    "All retries exhausted",
                    max_retries=config.max_retries,
                    error=str(e)
                )
                raise
    
    if last_exception:
        raise last_exception


def _calculate_delay(attempt: int, config: RetryConfig) -> float:
    """Calculate delay based on strategy."""
    if config.strategy == RetryStrategy.EXPONENTIAL:
        delay = config.initial_delay * (config.exponential_base ** attempt)
    elif config.strategy == RetryStrategy.LINEAR:
        delay = config.initial_delay * (attempt + 1)
    else:  # FIXED
        delay = config.initial_delay
    
    return min(delay, config.max_delay)


# Provider-specific retry configs
PROVIDER_RETRY_CONFIGS = {
    "openai": RetryConfig(
        max_retries=3,
        initial_delay=1.0,
        max_delay=30.0,
        retryable_exceptions=(Exception,)
    ),
    "anthropic": RetryConfig(
        max_retries=3,
        initial_delay=1.0,
        max_delay=30.0,
        retryable_exceptions=(Exception,)
    ),
    "default": RetryConfig(
        max_retries=2,
        initial_delay=0.5,
        max_delay=10.0,
        retryable_exceptions=(Exception,)
    )
}

