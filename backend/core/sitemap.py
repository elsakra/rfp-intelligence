"""
Sitemap parser — fetches /sitemap.xml and /robots.txt for procurement URLs.
"""
from __future__ import annotations

import logging
import re
from typing import Optional
from xml.etree import ElementTree

from core.scraper import fetch_page, normalize_url
from crawl.url_patterns import PROCUREMENT_KEYWORDS

logger = logging.getLogger(__name__)


async def find_sitemap_procurement_urls(domain: str, max_urls: int = 20) -> list[str]:
    """
    Fetch sitemap.xml (and robots.txt to find sitemap location),
    then filter for procurement-related URLs.
    """
    base = normalize_url(domain)
    sitemap_urls = [f"{base}/sitemap.xml"]

    # Check robots.txt for sitemap locations
    robots_url = f"{base}/robots.txt"
    robots_text = await fetch_page(robots_url, use_brightdata_fallback=False)
    if robots_text:
        for line in robots_text.splitlines():
            if line.lower().startswith("sitemap:"):
                url = line.split(":", 1)[1].strip()
                if url and url not in sitemap_urls:
                    sitemap_urls.append(url)

    all_page_urls: list[str] = []

    for sitemap_url in sitemap_urls[:3]:
        urls = await _parse_sitemap(sitemap_url)
        all_page_urls.extend(urls)

    # Filter for procurement-related URLs
    procurement_urls: list[str] = []
    for url in all_page_urls:
        lower = url.lower()
        if any(kw in lower for kw in PROCUREMENT_KEYWORDS):
            procurement_urls.append(url)
            if len(procurement_urls) >= max_urls:
                break

    return procurement_urls


async def _parse_sitemap(url: str) -> list[str]:
    """Parse a sitemap XML and return all <loc> URLs."""
    xml_text = await fetch_page(url, use_brightdata_fallback=False)
    if not xml_text:
        return []

    urls: list[str] = []
    try:
        root = ElementTree.fromstring(xml_text)
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}

        # Handle sitemap index (contains other sitemaps)
        for sitemap_tag in root.findall(".//sm:sitemap/sm:loc", ns):
            if sitemap_tag.text:
                child_urls = await _parse_sitemap(sitemap_tag.text.strip())
                urls.extend(child_urls)
                if len(urls) > 500:
                    break

        # Handle regular URL entries
        for url_tag in root.findall(".//sm:url/sm:loc", ns):
            if url_tag.text:
                urls.append(url_tag.text.strip())

        # Try without namespace (some sites omit it)
        if not urls:
            for loc in root.iter("loc"):
                if loc.text:
                    urls.append(loc.text.strip())

    except ElementTree.ParseError:
        logger.debug("Failed to parse sitemap XML from %s", url)

    return urls
