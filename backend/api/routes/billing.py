"""
Stripe billing endpoints — checkout, webhooks, and plan management.
"""
from __future__ import annotations

import logging

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from api.auth import verify_api_key
from config import STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET, FRONTEND_URL
from core.db import get_supabase

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/billing", tags=["Billing"])

stripe.api_key = STRIPE_SECRET_KEY

PLAN_PRICES: dict[str, int] = {
    "pro": 9900,       # $99/mo in cents
    "enterprise": 49900,  # $499/mo in cents
}


class CheckoutRequest(BaseModel):
    user_id: str
    plan: str  # "pro" or "enterprise"


@router.post("/checkout")
async def create_checkout(body: CheckoutRequest, _key: str = Depends(verify_api_key)):
    if body.plan not in PLAN_PRICES:
        raise HTTPException(400, f"Invalid plan: {body.plan}")

    sb = get_supabase()
    user = sb.table("users").select("*").eq("id", body.user_id).single().execute()
    if not user.data:
        raise HTTPException(404, "User not found")

    customer_id = user.data.get("stripe_customer_id")
    if not customer_id:
        customer = stripe.Customer.create(email=user.data["email"])
        customer_id = customer.id
        sb.table("users").update({"stripe_customer_id": customer_id}).eq(
            "id", body.user_id
        ).execute()

    session = stripe.checkout.Session.create(
        customer=customer_id,
        mode="subscription",
        line_items=[
            {
                "price_data": {
                    "currency": "usd",
                    "unit_amount": PLAN_PRICES[body.plan],
                    "recurring": {"interval": "month"},
                    "product_data": {"name": f"RFP Intelligence — {body.plan.title()}"},
                },
                "quantity": 1,
            }
        ],
        success_url=f"{FRONTEND_URL}/dashboard?checkout=success",
        cancel_url=f"{FRONTEND_URL}/dashboard?checkout=cancel",
        metadata={"user_id": body.user_id, "plan": body.plan},
    )
    return {"checkout_url": session.url}


@router.post("/webhook")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")

    try:
        event = stripe.Webhook.construct_event(payload, sig, STRIPE_WEBHOOK_SECRET)
    except (stripe.error.SignatureVerificationError, ValueError):
        raise HTTPException(400, "Invalid signature")

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        user_id = session["metadata"].get("user_id")
        plan = session["metadata"].get("plan")
        if user_id and plan:
            sb = get_supabase()
            sb.table("users").update({"plan": plan}).eq("id", user_id).execute()
            logger.info("Upgraded user %s to %s", user_id, plan)

    elif event["type"] == "customer.subscription.deleted":
        sub = event["data"]["object"]
        customer_id = sub["customer"]
        sb = get_supabase()
        sb.table("users").update({"plan": "free"}).eq(
            "stripe_customer_id", customer_id
        ).execute()
        logger.info("Downgraded customer %s to free", customer_id)

    return {"received": True}
