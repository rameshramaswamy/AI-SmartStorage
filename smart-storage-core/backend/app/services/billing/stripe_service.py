# Stripe Logic (Checkout, Webhooks)
import stripe
from app.core.config import settings
from app.db.models import User, SubscriptionPlan
import logging

logger = logging.getLogger(__name__)

class StripeService:
    def __init__(self):
        stripe.api_key = settings.STRIPE_SECRET_KEY
        self.webhook_secret = settings.STRIPE_WEBHOOK_SECRET
        
        # Define Price IDs (Create these in Stripe Dashboard)
        self.PRICES = {
            SubscriptionPlan.PRO: settings.STRIPE_PRICE_ID_PRO,
            SubscriptionPlan.ENTERPRISE: settings.STRIPE_PRICE_ID_ENT
        }

    async def create_checkout_session(self, user: User, plan: SubscriptionPlan) -> str:
        """
        Creates a Stripe Checkout Session and returns the URL.
        """
        if plan == SubscriptionPlan.FREE:
            raise ValueError("Cannot checkout for Free plan")

        price_id = self.PRICES.get(plan)
        if not price_id:
            raise ValueError("Invalid Plan")

        try:
            # Create or reuse Customer
            customer_id = user.stripe_customer_id
            if not customer_id:
                cust = stripe.Customer.create(email=user.email, metadata={"user_id": str(user.id)})
                customer_id = cust.id
                # Note: We should save this customer_id to DB immediately in the caller

            session = stripe.checkout.Session.create(
                customer=customer_id,
                payment_method_types=["card"],
                line_items=[{"price": price_id, "quantity": 1}],
                mode="subscription",
                success_url=f"{settings.FRONTEND_URL}/dashboard?checkout=success",
                cancel_url=f"{settings.FRONTEND_URL}/pricing?checkout=cancel",
                metadata={"user_id": str(user.id), "plan": plan.value}
            )
            return session.url
        except Exception as e:
            logger.error(f"Stripe Checkout Failed: {e}")
            raise e

    async def create_portal_session(self, user: User) -> str:
        """
        Manage existing subscription (cancel, update card).
        """
        if not user.stripe_customer_id:
            raise ValueError("No billing account found")

        session = stripe.billing_portal.Session.create(
            customer=user.stripe_customer_id,
            return_url=f"{settings.FRONTEND_URL}/dashboard"
        )
        return session.url

    def construct_event(self, payload: bytes, sig_header: str):
        return stripe.Webhook.construct_event(
            payload, sig_header, self.webhook_secret
        )

stripe_service = StripeService()