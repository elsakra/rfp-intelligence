"""
Alert preferences and history endpoints.
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from api.auth import verify_api_key
from core.db import get_supabase

router = APIRouter(prefix="/api/v1/alerts", tags=["Alerts"])


class AlertOut(BaseModel):
    id: int
    user_id: str
    opportunity_id: int
    relevance_score: float
    sent_at: str
    channel: str
    opened_at: Optional[str] = None
    clicked_at: Optional[str] = None
    saved: bool = False
    dismissed: bool = False


@router.get("/{user_id}", response_model=list[AlertOut])
async def list_alerts(
    user_id: str,
    limit: int = Query(50, le=200),
    offset: int = 0,
    _key: str = Depends(verify_api_key),
):
    sb = get_supabase()
    resp = (
        sb.table("alerts")
        .select("*")
        .eq("user_id", user_id)
        .order("sent_at", desc=True)
        .range(offset, offset + limit - 1)
        .execute()
    )
    return resp.data


@router.post("/{alert_id}/save")
async def save_alert(alert_id: int, _key: str = Depends(verify_api_key)):
    sb = get_supabase()
    sb.table("alerts").update({"saved": True}).eq("id", alert_id).execute()
    return {"status": "saved"}


@router.post("/{alert_id}/dismiss")
async def dismiss_alert(alert_id: int, _key: str = Depends(verify_api_key)):
    sb = get_supabase()
    sb.table("alerts").update({"dismissed": True}).eq("id", alert_id).execute()
    return {"status": "dismissed"}


@router.get("/{alert_id}/track/open")
async def track_open(alert_id: int):
    """Pixel-track email open — no auth required."""
    sb = get_supabase()
    sb.table("alerts").update({"opened_at": "now()"}).eq("id", alert_id).execute()
    return ""


@router.get("/{alert_id}/track/click")
async def track_click(alert_id: int):
    """Track click-through — no auth required."""
    sb = get_supabase()
    sb.table("alerts").update({"clicked_at": "now()"}).eq("id", alert_id).execute()
    return {"status": "tracked"}
