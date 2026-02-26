"""
Inngest function definitions — scheduled crawls and event-driven jobs.
"""
from __future__ import annotations

import logging

import inngest

from inngest.client import inngest_client

logger = logging.getLogger(__name__)


# ── Scheduled: daily monitoring crawl ─────────────────────────────────────────

@inngest_client.create_function(
    fn_id="daily-monitor-crawl",
    trigger=inngest.TriggerCron(cron="0 6 * * *"),  # 6 AM UTC daily
)
async def daily_monitor_crawl(ctx: inngest.Context) -> dict:
    from crawl.monitor import run_daily_monitor
    result = await run_daily_monitor()
    return result


# ── Scheduled: weekly discovery for unknown companies ─────────────────────────

@inngest_client.create_function(
    fn_id="weekly-discovery-crawl",
    trigger=inngest.TriggerCron(cron="0 2 * * 0"),  # 2 AM UTC Sundays
)
async def weekly_discovery_crawl(ctx: inngest.Context) -> dict:
    from crawl.discovery import run_batch_discovery
    result = await run_batch_discovery(batch_size=500, status_filter="unknown")
    return result


# ── Event-driven: discover a single company ───────────────────────────────────

@inngest_client.create_function(
    fn_id="discover-company",
    trigger=inngest.TriggerEvent(event="rfp/discover-company"),
)
async def discover_company(ctx: inngest.Context) -> dict:
    from crawl.discovery import discover_company_procurement
    data = ctx.event.data or {}
    company_id = data.get("company_id")
    if not company_id:
        return {"error": "company_id required"}
    result = await discover_company_procurement(int(company_id))
    return result


# ── Event-driven: match new opportunity to subscribers ────────────────────────

@inngest_client.create_function(
    fn_id="match-opportunity",
    trigger=inngest.TriggerEvent(event="rfp/new-opportunity"),
)
async def match_opportunity(ctx: inngest.Context) -> dict:
    from core.relevance import match_and_alert
    data = ctx.event.data or {}
    opportunity_id = data.get("opportunity_id")
    if not opportunity_id:
        return {"error": "opportunity_id required"}
    result = await match_and_alert(int(opportunity_id))
    return result


ALL_FUNCTIONS = [
    daily_monitor_crawl,
    weekly_discovery_crawl,
    discover_company,
    match_opportunity,
]
