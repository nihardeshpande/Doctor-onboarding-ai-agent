"""Retell AI voice service for follow-up calls with doctors.

Real calls are made only when RETELL_API_KEY, RETELL_AGENT_ID and
RETELL_FROM_NUMBER are all set; otherwise a demo call ID is returned so the
workflow never blocks on credentials (spec FR-5).
"""
from __future__ import annotations

import uuid

import httpx

from app.core.config import settings

RETELL_CREATE_CALL_URL = "https://api.retellai.com/v2/create-phone-call"


class RetellService:
    """Service for interacting with the Retell AI voice platform."""

    def initiate_call(
        self,
        doctor_name: str,
        doctor_phone: str,
        doctor_email: str,
    ) -> dict:
        """Start a call and return {"success", "call_id"} or {"success", "detail"}."""
        if not (settings.retell_api_key and settings.retell_agent_id and settings.retell_from_number):
            return {"success": True, "call_id": f"call-{uuid.uuid4().hex[:12]}"}

        if not doctor_phone:
            return {"success": False, "detail": "Doctor has no phone number on file"}

        try:
            response = httpx.post(
                RETELL_CREATE_CALL_URL,
                headers={"Authorization": f"Bearer {settings.retell_api_key}"},
                json={
                    "from_number": settings.retell_from_number,
                    "to_number": doctor_phone,
                    "override_agent_id": settings.retell_agent_id,
                    "retell_llm_dynamic_variables": {
                        "doctor_name": doctor_name,
                        "doctor_email": doctor_email,
                    },
                },
                timeout=30.0,
            )
            response.raise_for_status()
            return {"success": True, "call_id": response.json()["call_id"]}
        except httpx.HTTPError as e:
            return {"success": False, "detail": str(e)}


def get_retell_service() -> RetellService:
    return RetellService()
