from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError

from app.api.deps import RedisDep
from app.api.exception_handlers import register_exception_handlers
from app.api.routers.schedules import router as schedules_router
from app.api.routers.students import router as students_router
from app.db.redis import close_redis


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    # Shutdown: release the Redis connection pool
    await close_redis()


app = FastAPI(
    title="DashboardStudents API",
    description="API for managing students and lesson schedules",
    version="0.1.0",
    lifespan=lifespan,
)

register_exception_handlers(app)

app.include_router(
    students_router,
    prefix="/api/v1/students",
    tags=["Students"],
)

app.include_router(
    schedules_router,
    prefix="/api/v1/schedules",
    tags=["Schedules"],
)


@app.get("/", tags=["Health"])
def read_root():
    return {"message": "Welcome to DashboardStudents API"}


@app.get("/health", tags=["Health"])
async def health_check(redis: RedisDep):
    """503 if Redis is unreachable (the Docker HEALTHCHECK uses this endpoint)."""
    try:
        await redis.ping()
    except RedisError:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "error", "redis": "unavailable"},
        )
    return {"status": "ok", "redis": "ok"}
