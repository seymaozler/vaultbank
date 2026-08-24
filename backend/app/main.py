from contextlib import asynccontextmanager

from fastapi import FastAPI, status
from fastapi.responses import JSONResponse

from backend.app.api.main import api_router
from backend.app.core.config import settings
from backend.app.core.db import engine, init_db
from backend.app.core.health import ServiceStatus, health_checker
from backend.app.core.logging import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    logger.info("Database initialized successfully")
    yield
    logger.info("Shutting down")
    await engine.dispose()


app = FastAPI(
    title="VaultBank",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)


@app.get("/health")
async def health_check():
    health_status = await health_checker.check_all_services()

    if health_status["status"] == ServiceStatus.HEALTHY:
        status_code = status.HTTP_200_OK
    elif health_status["status"] == ServiceStatus.DEGRADED:
        status_code = status.HTTP_206_PARTIAL_CONTENT
    else:
        status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return JSONResponse(status_code=status_code, content=health_status)


app.include_router(api_router, prefix=settings.API_V1_STR)