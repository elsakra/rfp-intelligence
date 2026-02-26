"""
Daily change monitor — re-fetches known procurement pages, detects changes,
and triggers extraction for new/updated opportunities.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from core.db import get_supabase
from core.scraper import fetch_page, content_hash

logger = logging.getLogger(__name__)


async def run_daily_monitor() -> dict:
    """
    Re-fetch procurement pages for all companies with procurement signals.
    If content changed, store a new snapshot and trigger extraction.
    """
    sb = get_supabase()

    resp = (
        sb.table("companies")
        .select("id, domain, procurement_url, procurement_status")
        .neq("procurement_status", "no_signal")
        .neq("procurement_status", "unknown")
        .not_.is_("procurement_url", "null")
        .execute()
    )
    companies = resp.data
    logger.info("Daily monitor: checking %d companies", len(companies))

    changes_detected = 0
    errors = 0

    for company in companies:
        try:
            changed = await _check_company(sb, company)
            if changed:
                changes_detected += 1
        except Exception as exc:
            logger.error("Monitor error for %s: %s", company["domain"], exc)
            errors += 1

    # Update next_crawl_at for unknown companies (stale re-check)
    sb.table("companies").update({
        "next_crawl_at": datetime.now(timezone.utc).isoformat(),
    }).eq("procurement_status", "unknown").execute()

    return {
        "companies_checked": len(companies),
        "changes_detected": changes_detected,
        "errors": errors,
    }


async def _check_company(sb, company: dict) -> bool:
    """Check a single company for page changes. Returns True if changed."""
    url = company["procurement_url"]
    if not url:
        return False

    html = await fetch_page(url)
    if not html:
        return False

    new_hash = content_hash(html)

    # Get most recent snapshot for this URL
    prev = (
        sb.table("page_snapshots")
        .select("content_hash")
        .eq("company_id", company["id"])
        .eq("url", url)
        .order("fetched_at", desc=True)
        .limit(1)
        .execute()
    )

    if prev.data and prev.data[0]["content_hash"] == new_hash:
        return False  # no change

    # Content changed — save new snapshot
    from core.html_utils import extract_text
    from crawl.discovery import classify_page

    text = extract_text(html, max_chars=6000)
    classification = await classify_page(url, html)

    sb.table("page_snapshots").insert({
        "company_id": company["id"],
        "url": url,
        "content_hash": new_hash,
        "text_content": text[:10000],
        "page_type": classification.get("page_type", "irrelevant"),
        "ai_classification": classification,
        "ai_confidence": classification.get("confidence", 0),
    }).execute()

    # If the page has live opportunities, trigger extraction
    if classification.get("has_live_opportunities"):
        from core.extractor import extract_opportunities_from_page
        await extract_opportunities_from_page(
            company_id=company["id"],
            url=url,
            html=html,
        )

    sb.table("companies").update({
        "last_crawled_at": datetime.now(timezone.utc).isoformat(),
    }).eq("id", company["id"]).execute()

    logger.info("Change detected for %s at %s", company["domain"], url)
    return True
