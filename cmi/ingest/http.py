"""Polite HTTP client with rate limiting, caching, and retry logic."""

import hashlib
import json
import logging
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx

from cmi.config import get_settings

logger = logging.getLogger(__name__)


class RateLimiter:
    """Simple rate limiter to enforce minimum delay between requests."""

    def __init__(self, min_delay: float = 2.0):
        """Initialize rate limiter.

        Args:
            min_delay: Minimum seconds between requests.
        """
        self.min_delay = min_delay
        self._last_request_time: float | None = None

    def wait(self) -> None:
        """Wait if necessary to respect rate limit."""
        if self._last_request_time is None:
            self._last_request_time = time.time()
            return

        elapsed = time.time() - self._last_request_time
        if elapsed < self.min_delay:
            sleep_time = self.min_delay - elapsed
            logger.debug(f"Rate limiting: sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)

        self._last_request_time = time.time()


class ResponseCache:
    """File-based response cache with TTL support."""

    def __init__(self, cache_dir: Path | None = None, default_ttl_hours: int = 12):
        """Initialize cache.

        Args:
            cache_dir: Directory to store cached responses.
            default_ttl_hours: Default time-to-live in hours.
        """
        self.cache_dir = cache_dir or Path(".cache/responses")
        self.default_ttl = timedelta(hours=default_ttl_hours)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_cache_key(self, url: str) -> str:
        """Generate cache key from URL."""
        return hashlib.sha256(url.encode()).hexdigest()[:16]

    def _get_cache_paths(self, url: str) -> tuple[Path, Path]:
        """Get paths for cached content and metadata."""
        key = self._get_cache_key(url)
        return (
            self.cache_dir / f"{key}.html",
            self.cache_dir / f"{key}.meta.json",
        )

    def get(self, url: str) -> str | None:
        """Get cached response if valid.

        Args:
            url: The URL to look up.

        Returns:
            Cached content if valid, None otherwise.
        """
        content_path, meta_path = self._get_cache_paths(url)

        if not content_path.exists() or not meta_path.exists():
            return None

        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            expires_at = datetime.fromisoformat(meta["expires_at"])

            if datetime.now(timezone.utc) > expires_at:
                logger.debug(f"Cache expired for {url}")
                return None

            logger.debug(f"Cache hit for {url}")
            return content_path.read_text(encoding="utf-8")

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.warning(f"Invalid cache metadata for {url}: {e}")
            return None

    def set(self, url: str, content: str, ttl: timedelta | None = None) -> None:
        """Cache response content.

        Args:
            url: The URL being cached.
            content: The response content.
            ttl: Time-to-live (uses default if None).
        """
        ttl = ttl or self.default_ttl
        content_path, meta_path = self._get_cache_paths(url)

        now = datetime.now(timezone.utc)
        meta = {
            "url": url,
            "cached_at": now.isoformat(),
            "expires_at": (now + ttl).isoformat(),
        }

        content_path.write_text(content, encoding="utf-8")
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        logger.debug(f"Cached response for {url}")

    def clear(self) -> int:
        """Clear all cached responses.

        Returns:
            Number of entries cleared.
        """
        count = 0
        for path in self.cache_dir.glob("*"):
            path.unlink()
            count += 1
        return count // 2  # Each entry has 2 files


class PoliteHttpClient:
    """HTTP client with rate limiting, caching, and retry logic."""

    DEFAULT_HEADERS = {
        "User-Agent": "ListingIntelligence/1.0 (Portfolio Project)",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate",
    }

    def __init__(
        self,
        min_delay: float | None = None,
        timeout: int | None = None,
        max_retries: int | None = None,
        use_cache: bool = True,
        cache_dir: Path | None = None,
    ):
        """Initialize HTTP client.

        Args:
            min_delay: Minimum seconds between requests.
            timeout: Request timeout in seconds.
            max_retries: Maximum retry attempts.
            use_cache: Whether to use response caching.
            cache_dir: Directory for response cache.
        """
        settings = get_settings()

        self.timeout = timeout or settings.request_timeout
        self.max_retries = max_retries or settings.max_retries
        self.use_cache = use_cache

        self.rate_limiter = RateLimiter(min_delay or settings.request_delay)
        self.cache = ResponseCache(cache_dir) if use_cache else None

        self._client = httpx.Client(
            headers=self.DEFAULT_HEADERS,
            timeout=self.timeout,
            follow_redirects=True,
        )

        # Stats
        self.stats = {
            "requests": 0,
            "cache_hits": 0,
            "retries": 0,
            "errors": 0,
        }

    def close(self) -> None:
        """Close the HTTP client."""
        self._client.close()

    def __enter__(self) -> "PoliteHttpClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def get(self, url: str, use_cache: bool | None = None) -> str:
        """Fetch URL content with rate limiting and caching.

        Args:
            url: URL to fetch.
            use_cache: Override instance cache setting for this request.

        Returns:
            Response text content.

        Raises:
            httpx.HTTPError: If request fails after retries.
        """
        should_cache = use_cache if use_cache is not None else self.use_cache

        # Check cache first
        if should_cache and self.cache:
            cached = self.cache.get(url)
            if cached is not None:
                self.stats["cache_hits"] += 1
                return cached

        # Rate limit
        self.rate_limiter.wait()

        # Fetch with retries
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                self.stats["requests"] += 1
                logger.debug(f"Fetching {url} (attempt {attempt + 1})")

                response = self._client.get(url)
                response.raise_for_status()

                content = response.text

                # Cache successful response
                if should_cache and self.cache:
                    self.cache.set(url, content)

                return content

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    # Rate limited - exponential backoff
                    wait_time = (2 ** attempt) * 5
                    logger.warning(f"Rate limited, waiting {wait_time}s")
                    time.sleep(wait_time)
                    self.stats["retries"] += 1
                    last_error = e
                elif 400 <= e.response.status_code < 500:
                    # Client error - don't retry
                    self.stats["errors"] += 1
                    raise
                else:
                    # Server error - retry
                    wait_time = (2 ** attempt) * 2
                    logger.warning(f"Server error {e.response.status_code}, retrying in {wait_time}s")
                    time.sleep(wait_time)
                    self.stats["retries"] += 1
                    last_error = e

            except httpx.TimeoutException as e:
                wait_time = (2 ** attempt) * 2
                logger.warning(f"Timeout, retrying in {wait_time}s")
                time.sleep(wait_time)
                self.stats["retries"] += 1
                last_error = e

            except httpx.RequestError as e:
                self.stats["errors"] += 1
                logger.error(f"Request error: {e}")
                raise

        # All retries exhausted
        self.stats["errors"] += 1
        if last_error:
            raise last_error
        raise httpx.RequestError(f"Failed to fetch {url} after {self.max_retries} retries")

    def get_stats(self) -> dict[str, int]:
        """Get request statistics."""
        return self.stats.copy()

    def reset_stats(self) -> None:
        """Reset request statistics."""
        self.stats = {
            "requests": 0,
            "cache_hits": 0,
            "retries": 0,
            "errors": 0,
        }
