"""Unit tests for the HTTP client module."""

import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from cmi.ingest.http import RateLimiter, ResponseCache


class TestRateLimiter:
    """Tests for RateLimiter class."""

    def test_first_request_no_wait(self):
        """First request should not wait."""
        limiter = RateLimiter(min_delay=1.0)
        start = time.time()
        limiter.wait()
        elapsed = time.time() - start
        assert elapsed < 0.1  # Should be nearly instant

    def test_subsequent_request_waits(self):
        """Subsequent requests should wait for min_delay."""
        limiter = RateLimiter(min_delay=0.2)
        limiter.wait()  # First request
        start = time.time()
        limiter.wait()  # Second request should wait
        elapsed = time.time() - start
        assert elapsed >= 0.15  # Allow some tolerance

    def test_custom_delay(self):
        """Custom delay should be respected."""
        limiter = RateLimiter(min_delay=0.3)
        limiter.wait()
        start = time.time()
        limiter.wait()
        elapsed = time.time() - start
        assert elapsed >= 0.25


class TestResponseCache:
    """Tests for ResponseCache class."""

    def test_cache_miss_returns_none(self, tmp_path: Path):
        """Cache miss should return None."""
        cache = ResponseCache(cache_dir=tmp_path)
        result = cache.get("https://example.com/page")
        assert result is None

    def test_cache_hit_returns_content(self, tmp_path: Path):
        """Cache hit should return stored content."""
        cache = ResponseCache(cache_dir=tmp_path)
        url = "https://example.com/page"
        content = "<html>Test content</html>"

        cache.set(url, content)
        result = cache.get(url)

        assert result == content

    def test_cache_creates_files(self, tmp_path: Path):
        """Caching should create content and metadata files."""
        cache = ResponseCache(cache_dir=tmp_path)
        url = "https://example.com/page"

        cache.set(url, "content")

        files = list(tmp_path.glob("*"))
        assert len(files) == 2  # .html and .meta.json

    def test_cache_clear(self, tmp_path: Path):
        """Clear should remove all cached entries."""
        cache = ResponseCache(cache_dir=tmp_path)

        cache.set("https://example.com/1", "content1")
        cache.set("https://example.com/2", "content2")

        count = cache.clear()

        assert count == 2
        assert cache.get("https://example.com/1") is None

    def test_different_urls_different_keys(self, tmp_path: Path):
        """Different URLs should have different cache keys."""
        cache = ResponseCache(cache_dir=tmp_path)

        cache.set("https://example.com/page1", "content1")
        cache.set("https://example.com/page2", "content2")

        assert cache.get("https://example.com/page1") == "content1"
        assert cache.get("https://example.com/page2") == "content2"

    def test_cache_respects_ttl(self, tmp_path: Path):
        """Expired cache entries should return None."""
        from datetime import timedelta

        cache = ResponseCache(cache_dir=tmp_path, default_ttl_hours=0)
        url = "https://example.com/page"

        # Set with very short TTL (already expired)
        cache.set(url, "content", ttl=timedelta(seconds=-1))

        result = cache.get(url)
        assert result is None
