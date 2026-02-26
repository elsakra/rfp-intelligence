"""
HTML parsing utilities — extract text, links, and metadata from raw HTML.
"""
from __future__ import annotations

import re
from typing import Optional
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup


def extract_text(html: str, max_chars: int = 6000) -> str:
    """Strip tags and collapse whitespace, returning up to *max_chars*."""
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "svg", "path"]):
        tag.decompose()
    text = soup.get_text(separator=" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    return text[:max_chars]


def extract_title(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    tag = soup.find("title")
    return tag.get_text(strip=True) if tag else ""


def extract_links(html: str, base_url: str) -> list[dict]:
    """Return a list of {href, text} for all <a> tags."""
    soup = BeautifulSoup(html, "lxml")
    links = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        full = urljoin(base_url, href)
        links.append({"href": full, "text": a.get_text(strip=True)[:200]})
    return links


def extract_meta(html: str) -> dict:
    """Pull key <meta> tags."""
    soup = BeautifulSoup(html, "lxml")
    meta: dict = {}
    for tag in soup.find_all("meta"):
        name = tag.get("name", "").lower() or tag.get("property", "").lower()
        content = tag.get("content", "")
        if name in ("description", "og:description", "og:title", "keywords"):
            meta[name] = content
    return meta


_PLATFORM_SIGNALS: dict[str, list[str]] = {
    "coupa": ["coupa.com", "coupahost.com", "coupalink.com"],
    "oracle": ["oracle.com/isupplier", "procurement.oracle"],
    "sap_ariba": ["ariba.com", "sap.com/ariba"],
    "jaggaer": ["jaggaer.com", "sciquest.com"],
    "ivalua": ["ivalua.com"],
    "workday": ["workday.com", "myworkday.com"],
}


def detect_platform(html: str) -> Optional[str]:
    """Scan HTML for procurement platform fingerprints. Returns platform name or None."""
    lower = html.lower()
    for platform, signals in _PLATFORM_SIGNALS.items():
        for sig in signals:
            if sig in lower:
                return platform
    return None


def find_procurement_links(html: str, base_url: str) -> list[str]:
    """Return URLs from the page that look procurement-related."""
    keywords = [
        "supplier", "vendor", "procurement", "sourcing", "rfp", "rfq",
        "bid", "solicitation", "purchasing", "become-a-supplier",
        "doing-business", "partner", "supply-chain",
    ]
    results = []
    for link in extract_links(html, base_url):
        href_lower = link["href"].lower()
        text_lower = link["text"].lower()
        if any(kw in href_lower or kw in text_lower for kw in keywords):
            if urlparse(link["href"]).netloc == urlparse(base_url).netloc:
                results.append(link["href"])
    return list(dict.fromkeys(results))  # dedupe preserving order
