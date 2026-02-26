"""
API key authentication dependency.
"""
from fastapi import Header, HTTPException

from config import API_KEY


async def verify_api_key(x_api_key: str = Header(..., alias="X-API-Key")) -> str:
    if not API_KEY:
        return x_api_key  # no key configured → allow all (dev mode)
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key
