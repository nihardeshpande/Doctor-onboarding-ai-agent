"""Retell AI voice service for follow-up calls with doctors.

Real calls are made only when RETELL_API_KEY, RETELL_AGENT_ID and
RETELL_FROM_NUMBER are all set; otherwise a demo call ID is returned so the
workflow never blocks on credentials (spec FR-5).

Result contract (both modes):
    initiate_call  -> {"success": True, "call_id": str} | {"success": False, "detail": str}
    process_call_result -> {"success": True, "outcome": str, "transcript": str | None, "summary": str | None}
                           | {"success": False, "detail": str}
"""
from __future__ import annotations

import uuid

import httpx

from app.core.config import settings

RETELL_CREATE_CALL_URL = "https://api.retellai.com/v2/create-phone-call"
RETELL_GET_CALL_URL = "https://api.retellai.com/v2/get-call/{call_id}"

# Outcomes the workflow and webhook understand (spec 05 §Outcome Processing).
CALL_OUTCOMES = (
    "interested",
    "callback_requested",
    "not_interested",
    "no_answer",
    "wrong_number",
    "completed",
    "failed",
)

DEMO_CALL_OUTCOME = "callback_requested"


class RetellService:
    """Service for interacting with the Retell AI voice platform."""

    @staticmethod
    def _credentials_configured() -> bool:
        return bool(
            settings.retell_api_key
            and settings.retell_agent_id
            and settings.retell_from_number
        )

    def initiate_call(
        self,
        doctor_name: str,
        doctor_phone: str,
        doctor_email: str,
        doctor_specialization: str = "",
        outreach_id: str = "",
    ) -> dict:
        """Start a call and return {"success", "call_id"} or {"success", "detail"}."""
        if not self._credentials_configured():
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
                        "doctor_specialization": doctor_specialization,
                        "outreach_id": outreach_id,
                    },
                },
                timeout=30.0,
            )
            response.raise_for_status()
            return {"success": True, "call_id": response.json()["call_id"]}
        except (httpx.HTTPError, KeyError, ValueError) as e:
            return {"success": False, "detail": str(e)}

    def process_call_result(self, call_id: str) -> dict:
        """Fetch a completed call's outcome, transcript and summary.

        In demo mode returns a fixed, realistic outcome so tests are stable.
        """
        if not self._credentials_configured():
            return {
                "success": True,
                "outcome": DEMO_CALL_OUTCOME,
                "transcript": f"[demo] Call {call_id} simulated follow-up.",
                "summary": "Demo call: doctor asked for a callback.",
            }

        try:
            response = httpx.get(
                RETELL_GET_CALL_URL.format(call_id=call_id),
                headers={"Authorization": f"Bearer {settings.retell_api_key}"},
                timeout=30.0,
            )
            response.raise_for_status()
            data = response.json()
            analysis = data.get("call_analysis") or {}
            outcome = analysis.get("call_outcome") or data.get("call_status")
            if outcome not in CALL_OUTCOMES:
                outcome = "completed"
            return {
                "success": True,
                "outcome": outcome,
                "transcript": data.get("transcript"),
                "summary": analysis.get("call_summary"),
            }
        except (httpx.HTTPError, ValueError) as e:
            return {"success": False, "detail": str(e)}


def get_retell_service() -> RetellService:
    return RetellService()
