import logging

import redis.asyncio as aioredis

from config import (
    REDIS_HOST,
    REDIS_PORT,
    REDIS_PASSWORD,
    REDIS_SOCKET_CONNECT_TIMEOUT,
    REDIS_SOCKET_TIMEOUT,
)

logger = logging.getLogger(__name__)

_redis: aioredis.Redis | None = None


async def init_redis() -> None:
    global _redis

    _redis = aioredis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        password=REDIS_PASSWORD,
        decode_responses=True,
        socket_connect_timeout=REDIS_SOCKET_CONNECT_TIMEOUT,
        socket_timeout=REDIS_SOCKET_TIMEOUT,
    )

    try:
        await _redis.ping()
        logger.info("Redis ulanish muvaffaqiyatli.")
    except Exception:
        await _redis.aclose()
        _redis = None
        logger.exception("Redis bilan ulanishda xato yuz berdi.")
        raise


async def _get_redis() -> aioredis.Redis:
    if _redis is None:
        raise RuntimeError(
            "Redis ulanmagan. init_redis() chaqirilmagan."
        )
    return _redis


async def set_cache(
    key: str,
    value: str,
    cache_time: int = 60,
) -> bool:
    try:
        r = await _get_redis()
        await r.set(str(key), str(value), ex=cache_time)
        return True
    except Exception:
        logger.exception("set_cache xatosi [key=%s]", key)
        return False


async def get_cache(key: str) -> tuple[str | None, None]:
    try:
        r = await _get_redis()
        value = await r.get(str(key))
        return value, None
    except Exception:
        logger.exception("get_cache xatosi [key=%s]", key)
        return None, None


async def delete_cache(*keys: str) -> bool:
    try:
        r = await _get_redis()

        if keys:
            await r.delete(*[str(key) for key in keys])

        return True
    except Exception:
        logger.exception("delete_cache xatosi [keys=%s]", keys)
        return False


async def close_redis() -> None:
    global _redis

    if _redis is not None:
        try:
            await _redis.aclose()
            logger.info("Redis ulanishi yopildi.")
        except Exception:
            logger.exception("Redis yopishda xato yuz berdi.")
        finally:
            _redis = None
