"""
Opportunity feed and detail endpoints.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from api.auth import verify_api_key
from core.db import get_supabase

router = APIRouter(prefix="/api/v1/opportunities", tags=["Opportunities"])


class OpportunityOut(BaseModel):
    id: int
    company_id: int
    title: str
    summary: Optional[str] = None
    event_type: str = "other"
    categories: list[str] = []
    geography: str = ""
    due_date: Optional[date] = None
    posted_date: Optional[date] = None
    source_url: Optional[str] = None
    access_mode: str = "public"
    status: str = "active"
    ai_confidence: Optional[float] = None
    created_at: Optional[str] = None
    # joined
    company_name: Optional[str] = None
    company_domain: Optional[str] = None


@router.get("", response_model=list[OpportunityOut])
async def list_opportunities(
    status: Optional[str] = "active",
    event_type: Optional[str] = None,
    geography: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    _key: str = Depends(verify_api_key),
):
    sb = get_supabase()
    q = sb.table("opportunities").select(
        "*, companies!inner(name, domain)"
    )
    if status:
        q = q.eq("status", status)
    if event_type:
        q = q.eq("event_type", event_type)
    if geography:
        q = q.ilike("geography", f"%{geography}%")
    if search:
        q = q.or_(f"title.ilike.%{search}%,summary.ilike.%{search}%")
    q = q.order("created_at", desc=True).range(offset, offset + limit - 1)
    resp = q.execute()

    results = []
    for row in resp.data:
        company = row.pop("companies", {}) or {}
        row["company_name"] = company.get("name", "")
        row["company_domain"] = company.get("domain", "")
        results.append(row)
    return results


@router.get("/{opp_id}", response_model=OpportunityOut)
async def get_opportunity(opp_id: int, _key: str = Depends(verify_api_key)):
    sb = get_supabase()
    resp = (
        sb.table("opportunities")
        .select("*, companies!inner(name, domain)")
        .eq("id", opp_id)
        .single()
        .execute()
    )
    if not resp.data:
        raise HTTPException(404, "Opportunity not found")
    company = resp.data.pop("companies", {}) or {}
    resp.data["company_name"] = company.get("name", "")
    resp.data["company_domain"] = company.get("domain", "")
    return resp.data


@router.get("/relevant/{user_id}")
async def relevant_opportunities(
    user_id: str,
    limit: int = Query(20, le=100),
    _key: str = Depends(verify_api_key),
):
    """
    Return opportunities ranked by relevance to the user's profile embedding.
    Uses pgvector cosine distance via an RPC call.
    """
    sb = get_supabase()
    profile = (
        sb.table("subscriber_profiles")
        .select("profile_embedding")
        .eq("user_id", user_id)
        .limit(1)
        .single()
        .execute()
    )
    if not profile.data or not profile.data.get("profile_embedding"):
        raise HTTPException(400, "No subscriber profile found for this user")

    embedding = profile.data["profile_embedding"]
    resp = sb.rpc(
        "match_opportunities",
        {"query_embedding": embedding, "match_count": limit},
    ).execute()
    return resp.data or []
