"""
Procurement URL discovery — finds and classifies procurement pages for companies.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse

import httpx

from config import SERPER_API_KEY, CLASSIFICATION_CONFIDENCE_THRESHOLD
from core.db import get_supabase
from core.scraper import fetch_page, normalize_url, build_url, content_hash
from core.html_utils import (
    extract_text,
    extract_title,
    detect_platform,
    find_procurement_links,
)
from core.fingerprinter import fingerprint_platform
from core.ai import classify_json
from core.sitemap import find_sitemap_procurement_urls
from crawl.url_patterns import PROCUREMENT_PATHS, PROCUREMENT_SUBDOMAINS

logger = logging.getLogger(__name__)

# ── JSON schema for the page classifier ──────────────────────────────────────

PAGE_CLASSIFICATION_SCHEMA = {
    "type": "object",
    "properties": {
        "page_type": {
            "type": "string",
            "enum": [
                "procurement_hub",
                "supplier_registration",
                "portal_login",
                "opportunity_listing",
                "rfp_detail",
                "irrelevant",
            ],
        },
        "has_live_opportunities": {"type": "boolean"},
        "platform_detected": {
            "type": ["string", "null"],
        },
        "registration_required": {"type": "boolean"},
        "confidence": {"type": "number"},
        "evidence": {"type": "string"},
    },
    "required": [
        "page_type",
        "has_live_opportunities",
        "platform_detected",
        "registration_required",
        "confidence",
        "evidence",
    ],
    "additionalProperties": False,
}

CLASSIFIER_SYSTEM_PROMPT = """You are an expert at classifying company web pages related to procurement and supplier relationships.

Given the page title and text content, classify the page into exactly one type:
- procurement_hub: a central supplier/procurement information page
- supplier_registration: a page where new suppliers can register
- portal_login: a login page for an existing supplier portal
- opportunity_listing: a page listing current RFPs, RFQs, bids, or solicitations
- rfp_detail: a single RFP/RFQ/bid detail page
- irrelevant: not related to procurement/supplier relationships at all

Also determine:
- has_live_opportunities: true if the page shows actual current bids/RFPs/solicitations
- platform_detected: name of procurement platform if visible (coupa, oracle, sap_ariba, jaggaer, ivalua, workday) or null
- registration_required: true if accessing opportunities requires registration
- confidence: 0.0-1.0 your confidence in the classification
- evidence: a brief quote or observation supporting your classification

Return strict JSON matching the schema."""


async def classify_page(url: str, html: str) -> dict:
    """Classify a single page using AI."""
    title = extract_title(html)
    text = extract_text(html, max_chars=3000)
    platform_hint = detect_platform(html)

    # Use the deep fingerprinter for more accurate platform detection
    deep_platform = fingerprint_platform(html)
    platform_hint = deep_platform or platform_hint

    user_content = f"URL: {url}\nTitle: {title}\n\nPage text:\n{text}"
    if platform_hint:
        user_content += f"\n\n[Detected platform signal in HTML: {platform_hint}]"

    result = await classify_json(
        CLASSIFIER_SYSTEM_PROMPT,
        user_content,
    )
    if platform_hint and not result.get("platform_detected"):
        result["platform_detected"] = platform_hint
    return result


# ── Discovery pipeline for a single company ──────────────────────────────────

async def discover_company_procurement(company_id: int) -> dict:
    """
    Run the full discovery pipeline for one company:
    1. Probe known procurement URLs
    2. Search homepage for procurement links
    3. Google site search via Serper
    4. Classify all candidate pages
    5. Update company procurement profile
    """
    sb = get_supabase()
    company = sb.table("companies").select("*").eq("id", company_id).single().execute()
    if not company.data:
        return {"error": "Company not found"}

    domain = company.data["domain"]
    base = normalize_url(domain)
    logger.info("Discovering procurement for %s (id=%s)", domain, company_id)

    # Track the crawl job
    job = sb.table("crawl_jobs").insert({
        "company_id": company_id,
        "job_type": "discovery",
        "status": "running",
        "started_at": datetime.now(timezone.utc).isoformat(),
    }).execute()
    job_id = job.data[0]["id"]

    candidate_urls: list[str] = []

    # 1. Probe known procurement paths
    for path in PROCUREMENT_PATHS:
        candidate_urls.append(build_url(base, path))

    # 2. Probe subdomains
    parsed = urlparse(base)
    root_domain = parsed.netloc
    for sub in PROCUREMENT_SUBDOMAINS:
        candidate_urls.append(f"https://{sub}.{root_domain}")

    # 3. Fetch homepage and look for procurement links
    homepage_html = await fetch_page(base)
    if homepage_html:
        proc_links = find_procurement_links(homepage_html, base)
        candidate_urls.extend(proc_links)

    # 4. Sitemap parsing
    sitemap_urls = await find_sitemap_procurement_urls(domain)
    candidate_urls.extend(sitemap_urls)

    # 5. Google site search via Serper
    serper_urls = await _serper_site_search(domain)
    candidate_urls.extend(serper_urls)

    # Deduplicate
    seen: set[str] = set()
    unique_urls: list[str] = []
    for u in candidate_urls:
        normalized = u.rstrip("/").lower()
        if normalized not in seen:
            seen.add(normalized)
            unique_urls.append(u)

    # 5. Fetch and classify each candidate
    best_classification: Optional[dict] = None
    best_confidence = 0.0
    best_url = None
    snapshots_saved = 0

    for url in unique_urls:
        html = await fetch_page(url)
        if not html or len(html) < 200:
            continue

        c_hash = content_hash(html)
        text = extract_text(html, max_chars=6000)
        classification = await classify_page(url, html)

        # Save snapshot
        sb.table("page_snapshots").insert({
            "company_id": company_id,
            "url": url,
            "content_hash": c_hash,
            "text_content": text[:10000],
            "page_type": classification.get("page_type", "irrelevant"),
            "ai_classification": classification,
            "ai_confidence": classification.get("confidence", 0),
        }).execute()
        snapshots_saved += 1

        conf = classification.get("confidence", 0)
        page_type = classification.get("page_type", "irrelevant")
        if page_type != "irrelevant" and conf > best_confidence:
            best_confidence = conf
            best_classification = classification
            best_url = url

    # 6. Update the company's procurement profile
    update: dict = {
        "last_crawled_at": datetime.now(timezone.utc).isoformat(),
    }

    if best_classification and best_confidence >= CLASSIFICATION_CONFIDENCE_THRESHOLD:
        ptype = best_classification["page_type"]
        status_map = {
            "procurement_hub": "registration_only",
            "supplier_registration": "registration_only",
            "portal_login": "portal_detected",
            "opportunity_listing": "public_opportunities",
            "rfp_detail": "public_opportunities",
        }
        update["procurement_status"] = status_map.get(ptype, "no_signal")
        update["procurement_url"] = best_url

        if best_classification.get("registration_required"):
            update["supplier_registration_url"] = best_url
        if ptype == "portal_login":
            update["portal_url"] = best_url

        platform = best_classification.get("platform_detected")
        if platform:
            valid_platforms = ["coupa", "oracle", "sap_ariba", "jaggaer", "ivalua", "workday", "other"]
            update["procurement_platform"] = platform if platform in valid_platforms else "other"
    else:
        update["procurement_status"] = "no_signal"

    sb.table("companies").update(update).eq("id", company_id).execute()

    # Complete the job
    sb.table("crawl_jobs").update({
        "status": "completed",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "metadata": {
            "urls_probed": len(unique_urls),
            "snapshots_saved": snapshots_saved,
            "best_confidence": best_confidence,
            "best_url": best_url,
        },
    }).eq("id", job_id).execute()

    return {
        "company_id": company_id,
        "domain": domain,
        "urls_probed": len(unique_urls),
        "snapshots_saved": snapshots_saved,
        "procurement_status": update.get("procurement_status", "unknown"),
        "best_url": best_url,
        "best_confidence": best_confidence,
    }


async def _serper_site_search(domain: str) -> list[str]:
    """Use Serper.dev to find procurement pages via Google site search."""
    if not SERPER_API_KEY:
        return []

    query = f'site:{domain} (procurement OR supplier OR rfp OR "request for proposal" OR "become a supplier")'
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                "https://google.serper.dev/search",
                json={"q": query, "num": 10},
                headers={"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"},
            )
            resp.raise_for_status()
            data = resp.json()
    except Exception as exc:
        logger.warning("Serper search failed for %s: %s", domain, exc)
        return []

    urls = []
    for item in data.get("organic", []):
        link = item.get("link", "")
        if link:
            urls.append(link)
    return urls


# ── Batch discovery ───────────────────────────────────────────────────────────

async def run_batch_discovery(
    batch_size: int = 100,
    status_filter: str = "unknown",
) -> dict:
    """Discover procurement pages for a batch of companies."""
    sb = get_supabase()
    resp = (
        sb.table("companies")
        .select("id, domain")
        .eq("procurement_status", status_filter)
        .order("crawl_priority", desc=True)
        .limit(batch_size)
        .execute()
    )
    companies = resp.data

    results = []
    for company in companies:
        try:
            r = await discover_company_procurement(company["id"])
            results.append(r)
        except Exception as exc:
            logger.error("Discovery failed for %s: %s", company["domain"], exc)
            results.append({"company_id": company["id"], "error": str(exc)})

    return {
        "processed": len(results),
        "statuses": {r.get("procurement_status", "error"): 0 for r in results},
    }
