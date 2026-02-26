"""
RFP-DB — FastAPI application entry-point.
"""
from __future__ import annotations

import logging
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

app = FastAPI(
    title="RFP Intelligence API",
    description="Private-sector procurement opportunity intelligence.",
    version="0.1.0",
    docs_url="/docs",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register routers ─────────────────────────────────────────────────────────

from api.routes.companies import router as companies_router
from api.routes.opportunities import router as opportunities_router
from api.routes.profiles import router as profiles_router
from api.routes.alerts import router as alerts_router
from api.routes.billing import router as billing_router
from api.routes.admin import router as admin_router

app.include_router(companies_router)
app.include_router(opportunities_router)
app.include_router(profiles_router)
app.include_router(alerts_router)
app.include_router(billing_router)
app.include_router(admin_router)

# ── Inngest integration ──────────────────────────────────────────────────────

try:
    import inngest.fast_api
    from inngest.client import inngest_client
    from inngest.functions import ALL_FUNCTIONS
    inngest.fast_api.serve(app, inngest_client, ALL_FUNCTIONS)
    logging.info("Inngest functions registered")
except Exception as exc:
    logging.warning("Inngest not available: %s", exc)


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}
