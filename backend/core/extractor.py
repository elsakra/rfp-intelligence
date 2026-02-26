"""
AI opportunity extraction — pulls structured RFP/RFQ/RFI data from HTML.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import httpx

from config import INNGEST_EVENT_KEY
from core.ai import extract_json, embed_text
from core.db import get_supabase
from core.html_utils import extract_text, extract_title
from core.scraper import content_hash

logger = logging.getLogger(__name__)

EXTRACTION_SYSTEM_PROMPT = """You are an expert at extracting structured procurement opportunity data from web pages.

Given the page title and text content, extract ALL opportunities visible on the page.

For each opportunity, extract:
- title: the opportunity title/name
- summary: 1-2 sentence description
- event_type: one of "rfi", "rfp", "rfq", "auction", "renewal", "other"
- categories: list of product/service categories mentioned
- geography: location/region if specified
- due_date: deadline in YYYY-MM-DD format if visible, or null
- question_deadline: Q&A deadline in YYYY-MM-DD format if visible, or null
- posted_date: posting date in YYYY-MM-DD format if visible, or null
- access_mode: "public" if openly available, "login_required" if registration needed, "invite_only" if by invitation
- buyer_contact: contact name/email if visible, or null
- evidence: the exact text snippet that supports this extraction

If no opportunities are found, return an empty list.

Return JSON with a single key "opportunities" containing the array."""

EXTRACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "opportunities": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "summary": {"type": ["string", "null"]},
                    "event_type": {
                        "type": "string",
                        "enum": ["rfi", "rfp", "rfq", "auction", "renewal", "other"],
                    },
                    "categories": {"type": "array", "items": {"type": "string"}},
                    "geography": {"type": ["string", "null"]},
                    "due_date": {"type": ["string", "null"]},
                    "question_deadline": {"type": ["string", "null"]},
                    "posted_date": {"type": ["string", "null"]},
                    "access_mode": {
                        "type": "string",
                        "enum": ["public", "login_required", "invite_only"],
                    },
                    "buyer_contact": {"type": ["string", "null"]},
                    "evidence": {"type": "string"},
                },
                "required": [
                    "title", "summary", "event_type", "categories",
                    "geography", "due_date", "access_mode", "evidence",
                ],
                "additionalProperties": False,
            },
        },
    },
    "required": ["opportunities"],
    "additionalProperties": False,
}


async def extract_opportunities_from_page(
    company_id: int,
    url: str,
    html: str,
    snapshot_id: int | None = None,
) -> list[dict]:
    """
    Extract opportunities from an HTML page and insert them into the database.
    Returns list of inserted opportunity records.
    """
    title = extract_title(html)
    text = extract_text(html, max_chars=6000)

    user_content = f"URL: {url}\nTitle: {title}\n\nPage text:\n{text}"
    result = await extract_json(
        EXTRACTION_SYSTEM_PROMPT,
        user_content,
    )

    raw_opps = result.get("opportunities", [])
    if not raw_opps:
        return []

    sb = get_supabase()
    inserted = []

    for opp in raw_opps:
        opp_title = opp.get("title", "").strip()
        if not opp_title:
            continue

        # Generate embedding for relevance matching + dedup
        embed_input = f"{opp_title}. {opp.get('summary', '')}. Categories: {', '.join(opp.get('categories', []))}. Geography: {opp.get('geography', '')}"
        embedding = await embed_text(embed_input)

        # Check for near-duplicate using title + embedding similarity
        from core.deduper import is_duplicate
        dup_id = is_duplicate(company_id, opp_title, embedding)
        if dup_id:
            logger.debug("Skipping duplicate opp '%s' (matches id=%d)", opp_title, dup_id)
            continue

        record = {
            "company_id": company_id,
            "source_snapshot_id": snapshot_id,
            "title": opp_title,
            "summary": opp.get("summary"),
            "event_type": opp.get("event_type", "other"),
            "categories": opp.get("categories", []),
            "geography": opp.get("geography", ""),
            "due_date": opp.get("due_date"),
            "question_deadline": opp.get("question_deadline"),
            "posted_date": opp.get("posted_date"),
            "source_url": url,
            "access_mode": opp.get("access_mode", "public"),
            "status": "active",
            "ai_confidence": 0.85,
            "embedding": embedding,
            "raw_extracted_fields": opp,
        }
        resp = sb.table("opportunities").insert(record).execute()
        if resp.data:
            inserted.append(resp.data[0])

            # Fire Inngest event to match with subscribers
            if INNGEST_EVENT_KEY:
                try:
                    async with httpx.AsyncClient(timeout=10) as client:
                        await client.post(
                            f"https://inn.gs/e/{INNGEST_EVENT_KEY}",
                            json={
                                "name": "rfp/new-opportunity",
                                "data": {"opportunity_id": resp.data[0]["id"]},
                            },
                        )
                except Exception as exc:
                    logger.warning("Failed to fire match event: %s", exc)

    logger.info(
        "Extracted %d opportunities from %s (company_id=%d)",
        len(inserted), url, company_id,
    )
    return inserted
