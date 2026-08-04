from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request
from fastapi.responses import JSONResponse

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200/minute"],
)


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={
            "error": "rate_limit_exceeded",
            "detail": f"Too many requests. Limit: {exc.limit}. Try again later.",
            "retry_after": "60 seconds",
        },
        headers={
            "Retry-After": "60",
            "X-RateLimit-Limit": str(exc.limit),
        },
    )


UPLOAD_LIMIT = "10/minute"
EVALUATION_LIMIT = "5/minute"
AUTH_LIMIT = "20/minute"
GENERAL_LIMIT = "60/minute"
STRICT_LIMIT = "3/minute"
