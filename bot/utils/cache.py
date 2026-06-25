import logging
import redis.asyncio as aioredis
from decouple import config

logger = logging.getLogger(__name__)
_redis: aioredis.Redis | None = None


async def init_redis() -> None:
    global _redis
    _redis = aioredis.Redis(
        host=config("REDIS_HOST", default="redis_server"),
        port=int(config("REDIS_PORT", default=6379)),
        password=config("REDIS_PASSWORD", default=None),
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
        retry_on_timeout=True,
    )
    # Ulanishni tekshiramiz
    await _redis.ping()
    logger.info("Redis ulanish muvaffaqiyatli.")


async def _get_redis() -> aioredis.Redis:
    if _redis is None:
        raise RuntimeError("Redis ulanmagan. init_redis() chaqirilmagan.")
    return _redis


async def set_cache(key: str, value: str, cache_time: int = 60) -> bool:
    try:
        r = await _get_redis()
        await r.set(str(key), str(value), ex=cache_time)
        return True
    except Exception as e:
        logger.error("set_cache xatosi [key=%s]: %s", key, e)
        return False


async def get_cache(key: str) -> tuple[str | None, None]:
    try:
        r = await _get_redis()
        value = await r.get(str(key))
        return value, None
    except Exception as e:
        logger.error("get_cache xatosi [key=%s]: %s", key, e)
        return None, None


async def delete_cache(*keys: str) -> bool:
    try:
        r = await _get_redis()
        if keys:
            await r.delete(*[str(k) for k in keys])
        return True
    except Exception as e:
        logger.error("delete_cache xatosi [keys=%s]: %s", keys, e)
        return False


async def close_redis() -> None:
    global _redis
    if _redis:
        try:
            await _redis.aclose()
        except Exception as e:
            logger.error("Redis yopishda xato: %s", e)
        finally:
            _redis = None
# import time
# from typing import Any

# _cache_data = {}

# def set_cache(key, value, cache_time: int = 60):
#     expire_at = time.time() + cache_time
#     _cache_data[key] = {"data": value, "expire_at": expire_at}
#     return value

# def get_cache(key):
#     item = _cache_data.get(key)
#     if item:
#         if time.time() < item["expire_at"]:
#             return item["data"], item["expire_at"]
#         else:
#             del _cache_data[key]  # Vaqti o'tgan keshni xotiradan tozalash
#     return None, None

# def delete_cache(key: Any) -> bool:
#     return _cache_data.pop(str(key), None) is not None