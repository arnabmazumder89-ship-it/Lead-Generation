from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from contextlib import asynccontextmanager
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response
from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError
from .core.config import settings
from .database.session import engine
from .api import auth, leads, analytics, users, ai, tenants, ai_advanced, platforms, activities, scrapers
from .core.tenant_context import tenant_middleware
from .core.rate_limit import limiter, rate_limit_exceeded_handler
from .core.cache import cache
from slowapi.errors import RateLimitExceeded
import time


# Prometheus metrics
REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
REQUEST_LATENCY = Histogram('http_request_duration_seconds', 'HTTP request latency', ['method', 'endpoint'])


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Verify the database is reachable and migrated before serving traffic.

    Startup deliberately does NOT create tables or seed. Every uvicorn worker
    runs this, so doing DDL here means N processes racing on CREATE TYPE and
    N concurrent inserts of the same seed rows. Schema is owned by
    `python setup_database.py` (which runs the Alembic migrations).
    """
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            missing = not inspect(conn).has_table("users")
    except OperationalError as exc:
        raise RuntimeError(
            f"Cannot reach the database at {engine.url.host}:{engine.url.port}"
            f"/{engine.url.database} - {exc.orig}\n"
            "Start Postgres, then run: python setup_database.py"
        ) from exc

    if missing:
        raise RuntimeError(
            "Database is reachable but has no schema. "
            "Run: python setup_database.py"
        )

    print("🚀 Application startup complete")
    print(f"📊 Cache enabled: {cache.enabled}")
    print(f"⚡ Rate limiting enabled: {settings.RATE_LIMIT_ENABLED}")
    yield
    print("👋 Application shutdown")


# Create FastAPI application
app = FastAPI(
    title="Client Acquisition Platform",
    description="Capture leads, manage CRM pipeline, automate follow-ups, and analyze conversions",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add GZip compression for responses
if settings.ENABLE_GZIP:
    app.add_middleware(GZipMiddleware, minimum_size=1000)

# Add rate limiting
if settings.RATE_LIMIT_ENABLED:
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# Add tenant context middleware
app.middleware("http")(tenant_middleware)


# Middleware for request metrics
@app.middleware("http")
async def metrics_middleware(request, call_next):
    """Track request metrics for monitoring."""
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    
    # Record metrics
    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()
    
    REQUEST_LATENCY.labels(
        method=request.method,
        endpoint=request.url.path
    ).observe(duration)
    
    # Add performance headers
    response.headers["X-Process-Time"] = str(duration)
    
    return response

# Include routers
app.include_router(auth.router)
app.include_router(tenants.router)
app.include_router(leads.router)
app.include_router(analytics.router)
app.include_router(users.router)
app.include_router(ai.router)
app.include_router(ai_advanced.router)
app.include_router(platforms.router)
app.include_router(activities.router)
app.include_router(scrapers.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Client Acquisition Platform API",
        "version": "1.0.0",
        "status": "operational"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint with service status."""
    return {
        "status": "healthy",
        "cache": "enabled" if cache.enabled else "disabled",
        "rate_limiting": "enabled" if settings.RATE_LIMIT_ENABLED else "disabled"
    }


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
