import logging
import time
import traceback

logger = logging.getLogger("agent_router.cache")

_cache: dict[str, tuple[float, object]] = {}

DEFAULT_TTL = 300  # 5 minutes


def get(key: str) -> object | None:
    """Return cached value if it exists and hasn't expired."""
    try:
        entry = _cache.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if time.time() > expires_at:
            del _cache[key]
            logger.debug("Cache expired: %s", key)
            return None
        logger.debug("Cache hit: %s", key)
        return value
    except Exception:
        logger.error("Cache get error for key=%s:\n%s", key, traceback.format_exc())
        return None


def set(key: str, value: object, ttl: int = DEFAULT_TTL) -> None:
    """Store a value in cache with a TTL (seconds)."""
    try:
        _cache[key] = (time.time() + ttl, value)
        logger.debug("Cache set: %s (ttl=%ds)", key, ttl)
    except Exception:
        logger.error("Cache set error for key=%s:\n%s", key, traceback.format_exc())


def clear() -> None:
    """Clear all cached entries."""
    try:
        _cache.clear()
        logger.info("Cache cleared")
    except Exception:
        logger.error("Cache clear error:\n%s", traceback.format_exc())
