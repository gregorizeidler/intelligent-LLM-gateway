"""Middleware for authentication and rate limiting."""
from fastapi import Request, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import structlog

from auth import api_key_manager

logger = structlog.get_logger()
security = HTTPBearer(auto_error=False)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware."""
    
    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks and docs
        if request.url.path in ["/health", "/docs", "/openapi.json", "/redoc"]:
            return await call_next(request)
        
        # Get API key from header
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            api_key = auth_header.replace("Bearer ", "")
            
            # Check rate limit
            is_allowed, remaining = api_key_manager.check_rate_limit(api_key)
            
            if not is_allowed:
                return Response(
                    content='{"error": "Rate limit exceeded"}',
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    headers={
                        "X-RateLimit-Limit": "60",
                        "X-RateLimit-Remaining": "0",
                        "Retry-After": "60"
                    },
                    media_type="application/json"
                )
            
            # Add rate limit headers
            response = await call_next(request)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            response.headers["X-RateLimit-Limit"] = "60"
            return response
        
        # No API key - allow but log
        logger.warning("Request without API key", path=request.url.path)
        return await call_next(request)


class AuthMiddleware(BaseHTTPMiddleware):
    """Authentication middleware."""
    
    async def dispatch(self, request: Request, call_next):
        # Skip auth for health checks and docs
        if request.url.path in ["/health", "/docs", "/openapi.json", "/redoc", "/v1/stats"]:
            return await call_next(request)
        
        # Get API key
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing or invalid API key",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        api_key = auth_header.replace("Bearer ", "")
        user_info = api_key_manager.validate_api_key(api_key)
        
        if not user_info:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or revoked API key",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Add user info to request state
        request.state.user_id = user_info.get("user_id")
        request.state.api_key_hash = user_info.get("key_hash")
        
        return await call_next(request)

