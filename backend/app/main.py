import logging
import threading
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI
from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError

from .api import auth, discovery, opportunities, profile
from .core.config import settings
from .core.dependencies import require_same_origin
from .database.session import engine
from .worker import loop

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Never creates tables: the schema belongs to the migrations.
    try:
        with engine.connect() as conn:
            ready = inspect(conn).has_table("saved_searches")  # the newest table
    except OperationalError as exc:
        raise RuntimeError("Cannot reach Postgres. Start it, then run: python setup_database.py") from exc
    if not ready:
        raise RuntimeError(f"Database '{engine.url.database}' is not up to date. Run: python setup_database.py")

    stop = threading.Event()
    worker = threading.Thread(target=loop, args=(stop,), daemon=True)
    if settings.WORKER_ENABLED:
        worker.start()
    yield
    stop.set()
    if settings.WORKER_ENABLED:
        worker.join(timeout=5)


app = FastAPI(title="Global Startup Radar", version="0.1.0", lifespan=lifespan)

# No CORS: the UI reaches the API through its own origin (see vite.config.ts).
api = APIRouter(prefix="/api/v1", dependencies=[Depends(require_same_origin)])
for module in (auth, profile, discovery, opportunities):
    api.include_router(module.router)


@api.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}


app.include_router(api)
