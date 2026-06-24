# utils/cache.py
import time

cache_data = {}

def set_cache(key, value, cache_time: int = 60):
    """Ma'lumotni keshga yozadi."""
    expire_at = time.time() + cache_time
    cache_data[key] = {"data": value, "expire_at": expire_at}
    return value

def get_cache(key):
    """Keshdan ma'lumotni o'qiydi. Vaqti o'tgan bo'lsa o'chirib tashlaydi."""
    item = cache_data.get(key)
    if item:
        if time.time() < item["expire_at"]:
            return item["data"], item["expire_at"]
        else:
            del cache_data[key]  # Vaqti o'tgan keshni xotiradan tozalash
    return None, None
