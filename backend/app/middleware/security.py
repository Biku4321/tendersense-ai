from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

ALLOWED_MAGIC_BYTES = {
    b"%PDF": "pdf",
    b"PK\x03\x04": "docx",
    b"\x89PNG": "png",
    b"\xff\xd8\xff": "jpg",
    b"II*\x00": "tiff",
    b"MM\x00*": "tiff",
    b"RIFF": "webp",
}


def validate_file_magic(content: bytes) -> bool:
    if not content:
        return False
    for magic in ALLOWED_MAGIC_BYTES:
        if content[:len(magic)] == magic:
            return True
    return False


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)

        if not request.url.path.startswith(("/docs", "/redoc", "/openapi")):
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["X-XSS-Protection"] = "1; mode=block"
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

            from app.config import settings
            if settings.app_env == "production":
                response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline';"
            )

        return response
