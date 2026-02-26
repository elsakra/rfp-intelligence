"""
Opportunity deduplication — prevents inserting near-duplicate opportunities.

Uses both exact title matching and embedding cosine similarity.
"""
from __future__ import annotations

import logging
from typing import Optional

import numpy as np

from core.db import get_supabase

logger = logging.getLogger(__name__)

TITLE_SIMILARITY_THRESHOLD = 0.92


def is_duplicate(
    company_id: int,
    title: str,
    embedding: Optional[list[float]] = None,
) -> Optional[int]:
    """
    Check if an opportunity already exists for this company with a similar title.
    Returns the existing opportunity ID if duplicate, None otherwise.
    """
    sb = get_supabase()

    # Exact title match
    exact = (
        sb.table("opportunities")
        .select("id")
        .eq("company_id", company_id)
        .eq("title", title)
        .eq("status", "active")
        .limit(1)
        .execute()
    )
    if exact.data:
        return exact.data[0]["id"]

    # Fuzzy match via embedding similarity
    if embedding:
        recent = (
            sb.table("opportunities")
            .select("id, title, embedding")
            .eq("company_id", company_id)
            .eq("status", "active")
            .not_.is_("embedding", "null")
            .order("created_at", desc=True)
            .limit(50)
            .execute()
        )
        for row in recent.data:
            existing_emb = row.get("embedding")
            if not existing_emb:
                continue
            sim = _cosine(embedding, existing_emb)
            if sim >= TITLE_SIMILARITY_THRESHOLD:
                logger.debug(
                    "Duplicate detected: '%s' ~ '%s' (sim=%.3f)",
                    title, row["title"], sim,
                )
                return row["id"]

    return None


def _cosine(a: list[float], b: list[float]) -> float:
    va = np.array(a)
    vb = np.array(b)
    dot = np.dot(va, vb)
    norms = np.linalg.norm(va) * np.linalg.norm(vb)
    return float(dot / norms) if norms > 0 else 0.0
