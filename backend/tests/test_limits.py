from app.agents.context import strip_markdown_fence
from app.core.rate_limit import RateLimiter
from app.services.cache import TTLCache


def test_rate_limiter_blocks_after_limit_and_recovers():
    limiter = RateLimiter(max_requests=2, window_seconds=60)
    assert limiter.check("ip", now=0) == 0
    assert limiter.check("ip", now=1) == 0
    assert limiter.check("ip", now=2) == 58
    assert limiter.check("other", now=2) == 0
    assert limiter.check("ip", now=60) == 0


def test_rate_limiter_disabled_with_zero():
    limiter = RateLimiter(max_requests=0, window_seconds=60)
    assert all(limiter.check("ip", now=i) == 0 for i in range(100))


def test_ttl_cache_expiry_and_eviction():
    cache = TTLCache(ttl_seconds=10, max_entries=2)
    cache.set("a", "1", now=0)
    assert cache.get("a", now=5) == "1"
    assert cache.get("a", now=10) is None

    cache.set("a", "1", now=0)
    cache.set("b", "2", now=0)
    cache.set("c", "3", now=0)
    assert cache.get("a", now=1) is None
    assert cache.get("c", now=1) == "3"


def test_strip_markdown_fence():
    assert strip_markdown_fence("```markdown\n# Title\n\ntext\n```") == "# Title\n\ntext"
    assert strip_markdown_fence("# Title\n\n```bash\nls\n```") == "# Title\n\n```bash\nls\n```"
