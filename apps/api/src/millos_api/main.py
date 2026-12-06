from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from millos_api.config import get_settings
from millos_api.database import engine
from millos_api.routes import auth, operations

settings = get_settings()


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
app.include_router(operations.router, prefix="/api/v1")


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
