from __future__ import annotations
import time
from collections import OrderedDict
from threading import Lock
from typing import Any, Callable


class TTLCache:
    def __init__(self, capacity: int = 256, default_ttl_seconds: int = 30):
        self._cache: OrderedDict[str, tuple[Any, float]] = OrderedDict()
        self._capacity = capacity
        self._default_ttl = default_ttl_seconds
        self._lock = Lock()

    def get(self, key: str) -> Any | None:
        with self._lock:
            if key not in self._cache:
                return None
            value, expiry = self._cache[key]
            if time.time() > expiry:
                del self._cache[key]
                return None
            self._cache.move_to_end(key)
            return value

    def set(self, key: str, value: Any, ttl_seconds: int | None = None) -> None:
        with self._lock:
            ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
            self._cache[key] = (value, time.time() + ttl)
            self._cache.move_to_end(key)
            while len(self._cache) > self._capacity:
                self._cache.popitem(last=False)

    def delete(self, key: str) -> None:
        with self._lock:
            self._cache.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()

    def make_key(self, prefix: str, **kwargs) -> str:
        parts = [prefix]
        for k, v in sorted(kwargs.items()):
            if v is not None:
                parts.append(f"{k}={v}")
        return ":".join(parts)


query_cache = TTLCache(capacity=512, default_ttl_seconds=15)


async def cached_query(
    cache_key: str,
    db_call: Callable,
    ttl_seconds: int | None = None,
) -> Any:
    cached = query_cache.get(cache_key)
    if cached is not None:
        return cached
    result = await db_call()
    query_cache.set(cache_key, result, ttl_seconds)
    return result


def invalidate_cache(pattern: str | None = None) -> None:
    if pattern is None:
        query_cache.clear()
    else:
        keys_to_delete = [k for k in list(query_cache._cache.keys()) if k.startswith(pattern)]
        for k in keys_to_delete:
            query_cache.delete(k)
