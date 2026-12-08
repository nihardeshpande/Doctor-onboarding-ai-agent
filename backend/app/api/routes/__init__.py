"""Route definitions for the Doctor Outreach Agent API."""
from __future__ import annotations

from app.api.routes.outreach.__init__ import router as outreach_router
from app.api.routes.registration import router as registration_router
from app.api.routes.webhooks import router as webhooks_router
from app.api.routes.doctors import router as doctors_router

__all__ = [
    "outreach",
    "registration",
    "webhooks",
    "doctors",
]