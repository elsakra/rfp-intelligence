"""
Subscriber profile management endpoints.
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from api.auth import verify_api_key
from core.db import get_supabase
from core.ai import embed_text

router = APIRouter(prefix="/api/v1/profiles", tags=["Profiles"])


class ProfileCreate(BaseModel):
    user_id: str
    description: str
    categories: list[str] = []
    geographies: list[str] = []
    keywords: list[str] = []
    exclude_keywords: list[str] = []
    min_employee_count: Optional[int] = None
    max_employee_count: Optional[int] = None
    target_industries: list[str] = []


class ProfileOut(BaseModel):
    id: int
    user_id: str
    description: str
    categories: list[str] = []
    geographies: list[str] = []
    keywords: list[str] = []
    exclude_keywords: list[str] = []
    min_employee_count: Optional[int] = None
    max_employee_count: Optional[int] = None
    target_industries: list[str] = []


@router.post("", response_model=ProfileOut, status_code=201)
async def create_profile(body: ProfileCreate, _key: str = Depends(verify_api_key)):
    embed_input = _build_embed_text(body)
    embedding = await embed_text(embed_input)

    data = body.model_dump()
    data["profile_embedding"] = embedding

    sb = get_supabase()
    resp = sb.table("subscriber_profiles").insert(data).execute()
    return resp.data[0]


@router.put("/{profile_id}", response_model=ProfileOut)
async def update_profile(
    profile_id: int, body: ProfileCreate, _key: str = Depends(verify_api_key)
):
    embed_input = _build_embed_text(body)
    embedding = await embed_text(embed_input)

    data = body.model_dump()
    data["profile_embedding"] = embedding

    sb = get_supabase()
    resp = (
        sb.table("subscriber_profiles")
        .update(data)
        .eq("id", profile_id)
        .execute()
    )
    if not resp.data:
        raise HTTPException(404, "Profile not found")
    return resp.data[0]


@router.get("/{user_id}", response_model=list[ProfileOut])
async def get_profiles(user_id: str, _key: str = Depends(verify_api_key)):
    sb = get_supabase()
    resp = (
        sb.table("subscriber_profiles")
        .select("*")
        .eq("user_id", user_id)
        .execute()
    )
    return resp.data


def _build_embed_text(body: ProfileCreate) -> str:
    parts = [body.description]
    if body.categories:
        parts.append(f"Categories: {', '.join(body.categories)}")
    if body.keywords:
        parts.append(f"Keywords: {', '.join(body.keywords)}")
    if body.geographies:
        parts.append(f"Geographies: {', '.join(body.geographies)}")
    if body.target_industries:
        parts.append(f"Industries: {', '.join(body.target_industries)}")
    return ". ".join(parts)
