from fastapi import Request, HTTPException
from app.db.session import AsyncSessionLocal
from app.db.models import User, SubscriptionPlan
from sqlalchemy import select
from app.core.security import get_current_user_id_from_request # Helper needed

class SubscriptionMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        request = Request(scope, receive)
        path = request.url.path

        # 1. Define Premium Routes
        premium_routes = ["/api/v1/chats", "/api/v1/files/upload-url"]
        
        is_premium = any(path.startswith(route) for route in premium_routes)
        
        if is_premium:
            # 2. Check User Subscription
            # Note: This is expensive to do on every request. 
            # Optimization: Cache subscription status in Redis/JWT.
            try:
                # Mock logic for extracting ID from header
                # In real app, reuse the Dependency Injection logic or decode JWT
                token = request.headers.get("Authorization", "").replace("Bearer ", "")
                if token:
                    # Quick DB check (should be Redis in prod)
                    async with AsyncSessionLocal() as db:
                        result = await db.execute(select(User).where(User.id == token)) # token=uid mock
                        user = result.scalars().first()
                        
                        if not user or user.subscription_status != "active":
                             # Allow if Admin
                            if user.role != "super_admin":
                                response = self._error_response(403, "Subscription Required")
                                await response(scope, receive, send)
                                return
            except Exception:
                pass # Let auth middleware handle invalid tokens

        await self.app(scope, receive, send)

    def _error_response(self, status_code, message):
        from starlette.responses import JSONResponse
        return JSONResponse({"detail": message}, status_code=status_code)