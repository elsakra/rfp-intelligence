"""
Admin endpoints — crawl triggers, stats, and review queue.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from api.auth import verify_api_key
from core.db import get_supabase

router = APIRouter(prefix="/api/v1/admin", tags=["Admin"])


@router.get("/stats")
async def get_stats(_key: str = Depends(verify_api_key)):
    sb = get_supabase()

    companies = sb.table("companies").select("id", count="exact").execute()
    opportunities = sb.table("opportunities").select("id", count="exact").execute()
    users = sb.table("users").select("id", count="exact").execute()
    alerts = sb.table("alerts").select("id", count="exact").execute()

    status_counts = {}
    for status in ["unknown", "no_signal", "registration_only", "portal_detected", "public_opportunities"]:
        r = sb.table("companies").select("id", count="exact").eq("procurement_status", status).execute()
        status_counts[status] = r.count

    return {
        "total_companies": companies.count,
        "total_opportunities": opportunities.count,
        "total_users": users.count,
        "total_alerts": alerts.count,
        "companies_by_status": status_counts,
    }


@router.get("/review-queue")
async def review_queue(
    limit: int = Query(50, le=200),
    _key: str = Depends(verify_api_key),
):
    """Pages with low AI confidence that need human review."""
    sb = get_supabase()
    resp = (
        sb.table("page_snapshots")
        .select("*, companies!inner(domain, name)")
        .lt("ai_confidence", 0.7)
        .order("fetched_at", desc=True)
        .limit(limit)
        .execute()
    )
    return resp.data


@router.get("/crawl-jobs")
async def list_crawl_jobs(
    status: str | None = None,
    limit: int = Query(50, le=200),
    _key: str = Depends(verify_api_key),
):
    sb = get_supabase()
    q = sb.table("crawl_jobs").select("*")
    if status:
        q = q.eq("status", status)
    q = q.order("created_at", desc=True).limit(limit)
    resp = q.execute()
    return resp.data


@router.post("/trigger-batch-discovery")
async def trigger_batch_discovery(
    batch_size: int = 100,
    status_filter: str = "unknown",
    _key: str = Depends(verify_api_key),
):
    from crawl.discovery import run_batch_discovery
    result = await run_batch_discovery(batch_size=batch_size, status_filter=status_filter)
    return result
