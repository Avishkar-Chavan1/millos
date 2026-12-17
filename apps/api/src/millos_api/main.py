import json
import logging
from contextlib import asynccontextmanager
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from millos_api.config import get_settings
from millos_api.database import engine
from millos_api.routes import auth, connections, daily, operations, process, replay, workspaces

settings = get_settings()
request_logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield


app = FastAPI(
    title="MillOS API",
    version="0.1.0",
    description="Operational reporting API. No machine-control endpoints are provided.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.web_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Mill-ID", "Idempotency-Key"],
)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(workspaces.router, prefix="/api/v1")
app.include_router(operations.router, prefix="/api/v1")
app.include_router(daily.router, prefix="/api/v1")
app.include_router(process.router, prefix="/api/v1")
app.include_router(replay.router, prefix="/api/v1")
app.include_router(connections.router, prefix="/api/v1")


@app.middleware("http")
async def log_request(request: Request, call_next):
    request_id = uuid4().hex
    started = perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        request_logger.info(
            json.dumps(
                {
                    "event": "http_request",
                    "request_id": request_id,
                    "method": request.method,
                    "route": request.scope.get("route").path
                    if request.scope.get("route") is not None
                    else "unmatched",
                    "status_code": status_code,
                    "duration_ms": round((perf_counter() - started) * 1000, 1),
                }
            )
        )


@app.get("/health/live", tags=["health"])
def live():
    return {"status": "alive"}


@app.get("/health/ready", tags=["health"])
def ready():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ready", "database": "reachable"}
    except Exception as exc:
        # Avoid leaking connection strings or driver details.
        from fastapi import HTTPException

        raise HTTPException(status_code=503, detail="Database is unavailable") from exc
