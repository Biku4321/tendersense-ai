import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.core.logging_config import setup_logging, setup_sentry, RequestLoggingMiddleware
from app.db.database import engine, Base
from app.middleware.rate_limiter import limiter, rate_limit_exceeded_handler
from app.middleware.security import SecurityHeadersMiddleware

setup_logging()
setup_sentry()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting TenderSense AI v4...")
    async with engine.begin() as conn:
        import app.db.models  # noqa
        from app.api.routes.organization import OrganizationModel  # noqa
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database ready.")
    try:
        import redis
        r = redis.from_url(settings.redis_url, socket_connect_timeout=2)
        r.ping()
        logger.info("Redis connected.")
    except Exception:
        logger.warning("Redis not reachable — Celery disabled. Sync evaluation works.")
    yield
    logger.info("Shutting down gracefully...")
    await engine.dispose()


app = FastAPI(
    lifespan=lifespan,
    title="TenderSense AI",
    description="Explainable AI platform for government tender evaluation.",
    version="4.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestLoggingMiddleware)

allowed_origins = [
    "http://localhost:5173", "http://localhost:3000", "http://localhost:8000",
    "http://127.0.0.1:5173", "http://127.0.0.1:3000", "http://127.0.0.1:8000",
]
if settings.frontend_url not in allowed_origins:
    allowed_origins.append(settings.frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from app.auth.routes import router as auth_router
from app.api.routes import tender, bidder, evaluation, report
from app.api.routes.tasks import router as tasks_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.websocket_routes import router as ws_router
from app.api.routes.organization import router as org_router
from app.api.routes.intelligence import router as intelligence_router
from app.api.routes.templates import router as templates_router

app.include_router(auth_router)
app.include_router(tender.router)
app.include_router(bidder.router)
app.include_router(evaluation.router)
app.include_router(report.router)
app.include_router(tasks_router)
app.include_router(dashboard_router)
app.include_router(ws_router)
app.include_router(org_router)
app.include_router(intelligence_router)
app.include_router(templates_router)


@app.get("/health", tags=["meta"])
async def health():
    return {
        "status": "ok",
        "version": "4.0.0",
        "env": settings.app_env,
        "features": {
            "llm": bool(settings.gemini_api_key),
            "rag": bool(settings.gemini_api_key),
            "s3": settings.s3_enabled,
            "email": bool(settings.sendgrid_api_key),
            "sentry": bool(settings.sentry_dsn),
        },
    }


@app.get("/", tags=["meta"])
def root():
    return {"name": "TenderSense AI v4", "docs": "/docs"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
