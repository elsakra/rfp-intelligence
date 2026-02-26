"""
Configuration — loads environment variables and exposes constants.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

# ── Supabase ──────────────────────────────────────────────────────────────────
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "")
DATABASE_URL = os.getenv("DATABASE_URL", "")

# ── OpenAI ────────────────────────────────────────────────────────────────────
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL_CHEAP = "gpt-4o-mini"
OPENAI_MODEL_STRONG = "gpt-4o"
OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"
OPENAI_EMBEDDING_DIM = 1536

# ── BrightData ────────────────────────────────────────────────────────────────
BRIGHTDATA_API_KEY = os.getenv("BRIGHTDATA_API_KEY", "")
BRIGHTDATA_WEB_UNLOCKER_ZONE = os.getenv("BRIGHTDATA_WEB_UNLOCKER_ZONE", "web_unlocker1")

# ── Serper (Google search) ────────────────────────────────────────────────────
SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")

# ── Inngest ───────────────────────────────────────────────────────────────────
INNGEST_EVENT_KEY = os.getenv("INNGEST_EVENT_KEY", "")
INNGEST_SIGNING_KEY = os.getenv("INNGEST_SIGNING_KEY", "")

# ── Resend (email) ────────────────────────────────────────────────────────────
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")

# ── Stripe ────────────────────────────────────────────────────────────────────
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "")
STRIPE_PUBLISHABLE_KEY = os.getenv("STRIPE_PUBLISHABLE_KEY", "")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")

# ── App settings ──────────────────────────────────────────────────────────────
API_KEY = os.getenv("API_KEY", "")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
DEFAULT_TIMEOUT = 30  # seconds
MAX_CONCURRENT_CRAWLS = 10
CLASSIFICATION_CONFIDENCE_THRESHOLD = 0.7
RELEVANCE_SCORE_THRESHOLD = 0.55
