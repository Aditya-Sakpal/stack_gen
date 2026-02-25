import time
from utils import cache


def setup_function():
    cache.clear()


def test_set_and_get():
    cache.set("key1", {"data": 123})
    assert cache.get("key1") == {"data": 123}


def test_get_missing_key():
    assert cache.get("nonexistent") is None


def test_ttl_expiration():
    cache.set("expire_me", "value", ttl=1)
    assert cache.get("expire_me") == "value"
    time.sleep(1.1)
    assert cache.get("expire_me") is None


def test_clear():
    cache.set("a", 1)
    cache.set("b", 2)
    cache.clear()
    assert cache.get("a") is None
    assert cache.get("b") is None


def test_overwrite():
    cache.set("key", "old")
    cache.set("key", "new")
    assert cache.get("key") == "new"
