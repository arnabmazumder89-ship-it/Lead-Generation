"""Rate limiting configuration using slowapi."""
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request, Response
from fastapi.responses import JSONResponse


def get_client_identifier(request: Request) -> str:
    """
    Get client identifier for rate limiting.
    Uses user ID if authenticated, otherwise IP address.
    """
    # Try to get user from request state (set by auth middleware)
    if hasattr(request.state, "user") and request.state.user:
        return f"user:{request.state.user.id}"
    
    # Fall back to IP address
    return get_remote_address(request)


# Initialize limiter with Redis backend for distributed rate limiting
# Falls back to in-memory if Redis is not available
limiter = Limiter(
    key_func=get_client_identifier,
    default_limits=["1000/hour"],  # Default global limit
    storage_uri="redis://localhost:6379",  # Use Redis for distributed limiting
    strategy="fixed-window",  # Can be "fixed-window" or "moving-window"
)


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> Response:
    """Custom handler for rate limit exceeded errors."""
    return JSONResponse(
        status_code=429,
        content={
            "error": "Rate limit exceeded",
            "detail": f"You have exceeded the rate limit. Please try again later.",
            "retry_after": exc.retry_after if hasattr(exc, 'retry_after') else None
        },
        headers={"Retry-After": str(exc.retry_after if hasattr(exc, 'retry_after') else 60)}
    )


# Rate limit tiers for different endpoint types
RATE_LIMITS = {
    # Authentication endpoints - stricter limits to prevent brute force
    "auth_login": "5/minute",
    "auth_register": "3/minute",
    
    # AI endpoints - expensive operations
    "ai_query": "20/minute",
    "ai_advanced": "10/minute",
    "platform_search": "10/minute",
    
    # Scraping endpoints - resource intensive
    "scraper_run": "5/minute",
    "scraper_test": "10/minute",
    
    # Data modification endpoints
    "create_lead": "100/minute",
    "update_lead": "200/minute",
    
    # Read endpoints - more permissive
    "list_leads": "200/minute",
    "get_analytics": "100/minute",
    
    # Public endpoints
    "health_check": "1000/minute",
}
