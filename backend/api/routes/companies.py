"""
Company CRUD and search endpoints.
"""
from __future__ import annotations

import csv
import io
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from pydantic import BaseModel, Field

from api.auth import verify_api_key
from core.db import get_supabase

router = APIRouter(prefix="/api/v1/companies", tags=["Companies"])


class CompanyOut(BaseModel):
    id: int
    domain: str
    name: str
    employee_count: Optional[int] = None
    industry: str = ""
    hq_country: str = ""
    procurement_status: str = "unknown"
    procurement_platform: str = "none"
    procurement_url: Optional[str] = None
    supplier_registration_url: Optional[str] = None
    portal_url: Optional[str] = None


class CompanyCreate(BaseModel):
    domain: str
    name: str = ""
    employee_count: Optional[int] = None
    industry: str = ""
    hq_country: str = ""


@router.get("", response_model=list[CompanyOut])
async def list_companies(
    status: Optional[str] = None,
    industry: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = Query(50, le=500),
    offset: int = 0,
    _key: str = Depends(verify_api_key),
):
    sb = get_supabase()
    q = sb.table("companies").select("*")
    if status:
        q = q.eq("procurement_status", status)
    if industry:
        q = q.ilike("industry", f"%{industry}%")
    if search:
        q = q.or_(f"domain.ilike.%{search}%,name.ilike.%{search}%")
    q = q.order("crawl_priority", desc=True).range(offset, offset + limit - 1)
    resp = q.execute()
    return resp.data


@router.get("/{company_id}", response_model=CompanyOut)
async def get_company(company_id: int, _key: str = Depends(verify_api_key)):
    sb = get_supabase()
    resp = sb.table("companies").select("*").eq("id", company_id).single().execute()
    if not resp.data:
        raise HTTPException(404, "Company not found")
    return resp.data


@router.post("", response_model=CompanyOut, status_code=201)
async def create_company(body: CompanyCreate, _key: str = Depends(verify_api_key)):
    sb = get_supabase()
    resp = sb.table("companies").insert(body.model_dump()).execute()
    return resp.data[0]


@router.post("/bulk-csv", status_code=201)
async def upload_companies_csv(
    file: UploadFile = File(...),
    _key: str = Depends(verify_api_key),
):
    """
    Upload a CSV with columns: domain, name, employee_count, industry, hq_country.
    Upserts on domain.
    """
    content = await file.read()
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    rows = []
    for row in reader:
        rows.append({
            "domain": row.get("domain", "").strip().lower(),
            "name": row.get("name", "").strip(),
            "employee_count": int(row["employee_count"]) if row.get("employee_count") else None,
            "industry": row.get("industry", "").strip(),
            "hq_country": row.get("hq_country", "").strip(),
        })
    rows = [r for r in rows if r["domain"]]

    sb = get_supabase()
    batch_size = 500
    inserted = 0
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        sb.table("companies").upsert(batch, on_conflict="domain").execute()
        inserted += len(batch)

    return {"inserted": inserted, "total_rows": len(rows)}


@router.post("/{company_id}/trigger-discovery")
async def trigger_discovery(company_id: int, _key: str = Depends(verify_api_key)):
    """Trigger an async discovery crawl for a company via Inngest."""
    import httpx
    from config import INNGEST_EVENT_KEY

    if not INNGEST_EVENT_KEY:
        raise HTTPException(500, "INNGEST_EVENT_KEY not configured")

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"https://inn.gs/e/{INNGEST_EVENT_KEY}",
            json={"name": "rfp/discover-company", "data": {"company_id": company_id}},
        )
        resp.raise_for_status()
        data = resp.json()

    return {"status": "enqueued", "event_ids": data.get("ids", [])}
