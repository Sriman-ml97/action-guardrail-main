import time
from app.core.cache import TTLCache, query_cache, cached_query, invalidate_cache


class TestTTLCache:
    def test_get_set(self):
        cache = TTLCache(capacity=10, default_ttl_seconds=60)
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"

    def test_get_missing(self):
        cache = TTLCache(capacity=10)
        assert cache.get("nonexistent") is None

    def test_expiry(self):
        cache = TTLCache(capacity=10, default_ttl_seconds=1)
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        time.sleep(1.1)
        assert cache.get("key1") is None

    def test_custom_ttl(self):
        cache = TTLCache(capacity=10, default_ttl_seconds=60)
        cache.set("key1", "value1", ttl_seconds=2)
        assert cache.get("key1") == "value1"
        time.sleep(2.1)
        assert cache.get("key1") is None

    def test_capacity_eviction(self):
        cache = TTLCache(capacity=3, default_ttl_seconds=60)
        cache.set("a", 1)
        cache.set("b", 2)
        cache.set("c", 3)
        cache.set("d", 4)
        assert cache.get("a") is None
        assert cache.get("d") == 4

    def test_lru_ordering(self):
        cache = TTLCache(capacity=3, default_ttl_seconds=60)
        cache.set("a", 1)
        cache.set("b", 2)
        cache.set("c", 3)
        cache.get("a")
        cache.set("d", 4)
        assert cache.get("a") == 1
        assert cache.get("b") is None

    def test_delete(self):
        cache = TTLCache(capacity=10)
        cache.set("key1", "value1")
        cache.delete("key1")
        assert cache.get("key1") is None

    def test_clear(self):
        cache = TTLCache(capacity=10)
        cache.set("a", 1)
        cache.set("b", 2)
        cache.clear()
        assert cache.get("a") is None
        assert cache.get("b") is None

    def test_make_key(self):
        cache = TTLCache()
        key = cache.make_key("audit", page=1, decision="block")
        assert "audit" in key
        assert "page=1" in key

    def test_make_key_skips_none(self):
        cache = TTLCache()
        key = cache.make_key("test", a=1, b=None)
        assert "a=1" in key
        assert "b=" not in key


class TestQueryCache:
    def test_global_cache_exists(self):
        assert query_cache is not None
        assert query_cache._capacity == 512


class TestInvalidateCache:
    def test_invalidate_all(self):
        query_cache.set("test:1", "value1")
        query_cache.set("test:2", "value2")
        invalidate_cache()
        assert query_cache.get("test:1") is None
        assert query_cache.get("test:2") is None

    def test_invalidate_pattern(self):
        query_cache.set("audit:1", "v1")
        query_cache.set("audit:2", "v2")
        query_cache.set("other:1", "v3")
        invalidate_cache("audit")
        assert query_cache.get("audit:1") is None
        assert query_cache.get("audit:2") is None
        assert query_cache.get("other:1") is not None
        query_cache.clear()
