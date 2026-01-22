from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.db.session import get_db
from app.services.billing.stripe_service import stripe_service
from app.db.models import User, SubscriptionPlan
import logging
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/webhook")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    try:
        event = stripe_service.construct_event(payload, sig_header)
    except Exception as e:
        logger.error(f"Webhook signature verification failed: {e}")
        raise HTTPException(status_code=400, detail="Invalid signature")

    event_type = event["type"]
    data = event["data"]["object"]

    if event_type == "checkout.session.completed":
        # New Subscription Started
        user_id = data["metadata"]["user_id"]
        customer_id = data["customer"]
        # Stripe IDs
        
        await _update_subscription(db, user_id, customer_id, "active")

    elif event_type == "invoice.payment_succeeded":
        # Recurring Payment Success
        customer_id = data["customer"]
        # Find user by customer_id and extend access
        await _update_status_by_customer(db, customer_id, "active")

    elif event_type == "customer.subscription.deleted":
        # Cancelled / Expired
        customer_id = data["customer"]
        await _update_status_by_customer(db, customer_id, "inactive")

    return {"status": "success"}

async def _update_subscription(db, user_id, customer_id, status):
    # Execute Update
    stmt = update(User).where(User.id == user_id).values(
        stripe_customer_id=customer_id,
        subscription_status=status
    )
    await db.execute(stmt)
    await db.commit()

async def _update_status_by_customer(db, customer_id, status):
    stmt = update(User).where(User.stripe_customer_id == customer_id).values(
        subscription_status=status
    )
    await db.execute(stmt)
    await db.commit()