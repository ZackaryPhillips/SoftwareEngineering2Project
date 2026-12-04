from cache import RecentCache

def full_cache():
    cache = RecentCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    return cache

def test_reading_keeps_a_value():
    cache = full_cache()
    cache.get("a")
    cache.put("c", 3)
    assert (cache.get("a"), cache.get("b"), cache.get("c")) == (1, None, 3)

def test_updating_keeps_a_value():
    cache = full_cache()
    cache.put("a", 10)
    cache.put("c", 3)
    assert (cache.get("a"), cache.get("b"), cache.get("c")) == (10, None, 3)

def test_drops_oldest():
    cache = full_cache()
    cache.put("c", 3)
    assert (cache.get("a"), cache.get("b"), cache.get("c")) == (None, 2, 3)

def test_missing_key():
    assert full_cache().get("z") is None
