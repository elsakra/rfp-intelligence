"""
Relevance matching — cosine similarity + hard filters, then alert delivery.
"""
from __future__ import annotations

import logging
from typing import Optional

import numpy as np
import resend

from config import RESEND_API_KEY, FRONTEND_URL, RELEVANCE_SCORE_THRESHOLD
from core.db import get_supabase

logger = logging.getLogger(__name__)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    va = np.array(a)
    vb = np.array(b)
    dot = np.dot(va, vb)
    norm = np.linalg.norm(va) * np.linalg.norm(vb)
    if norm == 0:
        return 0.0
    return float(dot / norm)


async def match_and_alert(opportunity_id: int) -> dict:
    """
    Match a new opportunity against all subscriber profiles,
    then send alerts for above-threshold matches.
    """
    sb = get_supabase()

    opp = (
        sb.table("opportunities")
        .select("*, companies!inner(name, domain)")
        .eq("id", opportunity_id)
        .single()
        .execute()
    )
    if not opp.data:
        return {"error": "Opportunity not found"}

    opp_data = opp.data
    opp_embedding = opp_data.get("embedding")
    if not opp_embedding:
        return {"error": "Opportunity has no embedding"}

    company_info = opp_data.pop("companies", {}) or {}

    # Fetch all subscriber profiles that have an embedding
    profiles = (
        sb.table("subscriber_profiles")
        .select("*, users!inner(id, email, company_name, plan, alert_preferences)")
        .not_.is_("profile_embedding", "null")
        .execute()
    )

    matches_sent = 0
    for profile in profiles.data:
        user = profile.get("users", {})
        if not user:
            continue

        # Hard filters
        if not _passes_hard_filters(opp_data, company_info, profile):
            continue

        # Cosine similarity
        score = cosine_similarity(opp_embedding, profile["profile_embedding"])
        if score < RELEVANCE_SCORE_THRESHOLD:
            continue

        # Check plan limits
        if user.get("plan") == "free":
            month_alerts = (
                sb.table("alerts")
                .select("id", count="exact")
                .eq("user_id", user["id"])
                .gte("sent_at", _start_of_month())
                .execute()
            )
            if month_alerts.count and month_alerts.count >= 10:
                continue

        # Create alert
        sb.table("alerts").insert({
            "user_id": user["id"],
            "opportunity_id": opportunity_id,
            "relevance_score": round(score, 4),
            "channel": "email",
        }).execute()

        # Send email
        await _send_alert_email(
            user_email=user["email"],
            opportunity=opp_data,
            company_name=company_info.get("name", ""),
            relevance_score=score,
        )
        matches_sent += 1

    logger.info(
        "Matched opportunity %d: %d alerts sent", opportunity_id, matches_sent
    )
    return {"opportunity_id": opportunity_id, "alerts_sent": matches_sent}


def _passes_hard_filters(opp: dict, company: dict, profile: dict) -> bool:
    """Apply non-embedding filters."""
    # Geography filter
    if profile.get("geographies"):
        opp_geo = (opp.get("geography") or "").lower()
        if opp_geo and not any(g.lower() in opp_geo for g in profile["geographies"]):
            return False

    # Exclude keywords
    if profile.get("exclude_keywords"):
        text = f"{opp.get('title', '')} {opp.get('summary', '')}".lower()
        if any(kw.lower() in text for kw in profile["exclude_keywords"]):
            return False

    # Industry filter
    if profile.get("target_industries"):
        company_industry = (company.get("industry") or "").lower()
        if company_industry and not any(
            ind.lower() in company_industry for ind in profile["target_industries"]
        ):
            return False

    return True


def _start_of_month() -> str:
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()


async def _send_alert_email(
    user_email: str,
    opportunity: dict,
    company_name: str,
    relevance_score: float,
) -> None:
    if not RESEND_API_KEY:
        logger.warning("RESEND_API_KEY not set — skipping email")
        return

    resend.api_key = RESEND_API_KEY
    score_pct = int(relevance_score * 100)
    opp_title = opportunity.get("title", "New Opportunity")
    due = opportunity.get("due_date", "Not specified")
    geo = opportunity.get("geography", "Not specified")
    categories = ", ".join(opportunity.get("categories", [])) or "General"

    html_body = f"""
    <div style="font-family: sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #1a1a2e;">New RFP Match — {score_pct}% Relevant</h2>
        <div style="background: #f4f4f8; padding: 20px; border-radius: 8px; margin: 16px 0;">
            <h3 style="margin: 0 0 8px 0;">{opp_title}</h3>
            <p style="color: #666; margin: 4px 0;"><strong>Buyer:</strong> {company_name}</p>
            <p style="color: #666; margin: 4px 0;"><strong>Due:</strong> {due}</p>
            <p style="color: #666; margin: 4px 0;"><strong>Geography:</strong> {geo}</p>
            <p style="color: #666; margin: 4px 0;"><strong>Categories:</strong> {categories}</p>
        </div>
        <p>{opportunity.get('summary', '')}</p>
        <a href="{FRONTEND_URL}/dashboard/opportunities/{opportunity.get('id', '')}"
           style="display: inline-block; background: #4f46e5; color: white;
                  padding: 12px 24px; border-radius: 6px; text-decoration: none;
                  margin-top: 16px;">
            View Opportunity
        </a>
        <p style="color: #999; font-size: 12px; margin-top: 24px;">
            You're receiving this because it matches your procurement profile.
        </p>
    </div>
    """

    try:
        resend.Emails.send({
            "from": "RFP Intelligence <alerts@rfpintel.com>",
            "to": [user_email],
            "subject": f"New RFP Match: {opp_title} ({score_pct}% fit)",
            "html": html_body,
        })
    except Exception as exc:
        logger.error("Failed to send alert email to %s: %s", user_email, exc)
