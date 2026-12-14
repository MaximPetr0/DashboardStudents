from redis.asyncio import Redis

from app.core.config import settings

# One client per process; it holds a connection pool and connects lazily,
# so importing this module does not require Redis to be up.
redis_client: Redis = Redis.from_url(
    settings.REDIS_URL,
    decode_responses=True,  # return str instead of bytes
    socket_connect_timeout=1,
    socket_timeout=1,
    health_check_interval=30,
)


async def get_redis() -> Redis:
    return redis_client


async def close_redis() -> None:
    await redis_client.aclose()
