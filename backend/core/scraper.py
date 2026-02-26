"""
Web page fetcher — direct httpx with BrightData Web Unlocker fallback.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
from typing import Optional
from urllib.parse import urlparse, urljoin

import httpx

from config import (
    BRIGHTDATA_API_KEY,
    BRIGHTDATA_WEB_UNLOCKER_ZONE,
    DEFAULT_TIMEOUT,
)

logger = logging.getLogger(__name__)

_DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

MAX_RETRIES = 3
BACKOFF = [3, 6, 12]

# Concurrency guards
_http_sem = asyncio.Semaphore(20)
_bd_sem = asyncio.Semaphore(5)


async def fetch_page(
    url: str,
    *,
    timeout: int = DEFAULT_TIMEOUT,
    use_brightdata_fallback: bool = True,
) -> Optional[str]:
    """Fetch *url* and return HTML text, or None on failure."""
    need_fallback = False

    async with _http_sem:
        try:
            async with httpx.AsyncClient(
                timeout=timeout, follow_redirects=True, headers=_DEFAULT_HEADERS
            ) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                return resp.text
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in (403, 429, 503):
                need_fallback = True
            else:
                logger.debug("HTTP %s for %s", exc.response.status_code, url)
        except httpx.RequestError:
            need_fallback = True

    if need_fallback and use_brightdata_fallback:
        return await _fetch_with_brightdata(url, timeout)
    return None


async def _fetch_with_brightdata(url: str, timeout: int = DEFAULT_TIMEOUT) -> Optional[str]:
    if not BRIGHTDATA_API_KEY:
        return None

    payload = {
        "zone": BRIGHTDATA_WEB_UNLOCKER_ZONE,
        "url": url,
        "format": "raw",
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {BRIGHTDATA_API_KEY}",
    }

    for attempt in range(MAX_RETRIES):
        async with _bd_sem:
            try:
                async with httpx.AsyncClient(timeout=timeout * 2) as client:
                    resp = await client.post(
                        "https://api.brightdata.com/request",
                        json=payload,
                        headers=headers,
                    )
                    if resp.status_code == 429:
                        await asyncio.sleep(BACKOFF[min(attempt, len(BACKOFF) - 1)])
                        continue
                    resp.raise_for_status()
                    return resp.text
            except httpx.TimeoutException:
                await asyncio.sleep(BACKOFF[min(attempt, len(BACKOFF) - 1)])
            except Exception:
                break
    return None


async def fetch_multiple(urls: list[str], timeout: int = DEFAULT_TIMEOUT) -> dict[str, Optional[str]]:
    """Fetch several URLs concurrently and return {url: html_or_None}."""
    tasks = {url: fetch_page(url, timeout=timeout) for url in urls}
    results: dict[str, Optional[str]] = {}
    for url, coro in tasks.items():
        results[url] = await coro
    return results


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def normalize_url(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url.rstrip("/")


def get_base_url(url: str) -> str:
    parsed = urlparse(normalize_url(url))
    return f"{parsed.scheme}://{parsed.netloc}"


def build_url(base: str, path: str) -> str:
    return urljoin(normalize_url(base), path)
