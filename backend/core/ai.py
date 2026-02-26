"""
OpenAI helpers — classification, extraction, and embeddings.
"""
from __future__ import annotations

import json
import logging
from typing import Any

import openai

from config import (
    OPENAI_API_KEY,
    OPENAI_MODEL_CHEAP,
    OPENAI_MODEL_STRONG,
    OPENAI_EMBEDDING_MODEL,
    OPENAI_EMBEDDING_DIM,
)

logger = logging.getLogger(__name__)

_client: openai.AsyncOpenAI | None = None


def _get_client() -> openai.AsyncOpenAI:
    global _client
    if _client is None:
        if not OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY is required")
        _client = openai.AsyncOpenAI(api_key=OPENAI_API_KEY)
    return _client


# ── Structured JSON completions ──────────────────────────────────────────────

async def classify_json(
    system_prompt: str,
    user_content: str,
    *,
    json_schema: dict[str, Any] | None = None,
    model: str | None = None,
    temperature: float = 0.0,
) -> dict[str, Any]:
    """Call the cheap model and force JSON output."""
    client = _get_client()
    kwargs: dict[str, Any] = {
        "model": model or OPENAI_MODEL_CHEAP,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
    }
    if json_schema:
        kwargs["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "result", "strict": True, "schema": json_schema},
        }
    else:
        kwargs["response_format"] = {"type": "json_object"}

    resp = await client.chat.completions.create(**kwargs)
    text = resp.choices[0].message.content or "{}"
    return json.loads(text)


async def extract_json(
    system_prompt: str,
    user_content: str,
    *,
    json_schema: dict[str, Any] | None = None,
    model: str | None = None,
    temperature: float = 0.0,
) -> dict[str, Any]:
    """Call the strong model and force JSON output."""
    return await classify_json(
        system_prompt,
        user_content,
        json_schema=json_schema,
        model=model or OPENAI_MODEL_STRONG,
        temperature=temperature,
    )


# ── Embeddings ────────────────────────────────────────────────────────────────

async def embed_text(text: str) -> list[float]:
    """Return a 1536-dim embedding for *text*."""
    client = _get_client()
    resp = await client.embeddings.create(
        model=OPENAI_EMBEDDING_MODEL,
        input=text,
        dimensions=OPENAI_EMBEDDING_DIM,
    )
    return resp.data[0].embedding


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """Batch-embed a list of texts."""
    client = _get_client()
    resp = await client.embeddings.create(
        model=OPENAI_EMBEDDING_MODEL,
        input=texts,
        dimensions=OPENAI_EMBEDDING_DIM,
    )
    return [item.embedding for item in sorted(resp.data, key=lambda d: d.index)]
