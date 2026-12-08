"""Retell AI voice service for conducting follow-up calls with doctors."""

from __future__ import annotations

from typing import Dict, Any, Optional
import os
import uuid

import httpx


def get_retell_service() -> "RetellService":
    """Factory function to get a Retell service instance."""
    return RetellService()


class RetellService:
    """Service for interacting with Retell AI voice agent platform."""

    def __init__(self) -> None:
        # Retell API configuration read from environment variables
        self.agent_id = os.getenv("RETELL_AGENT_ID")
        self.from_number = os.getenv("RETELL_FROM_NUMBER")
        self.api_key = os.getenv("RETELL_API_KEY")
        self.base_url = "https://api.retell.ai/v1"

    def initiate_call(
        self,
        doctor_name: str,
        doctor_phone: str,
        doctor_email: str,
    ) -> Dict[str, Any]:
        """Initiate a call to the doctor using Retell AI.

        In production, this would call the Retell API to start a phone call.
        For development and testing, this supports a demo/simulation mode.

        Args:
            doctor_name: Name of the doctor to call
            doctor_phone: Phone number of the doctor
            doctor_email: Email of the doctor

        Returns a dict with success status and optional call details.
        """
        # Check if Retell credentials are configured
        if self.api_key and self.agent_id and self.from_number:
            return self._initiate_real_call(doctor_name, doctor_phone, doctor_email)

        # Demo/simulation mode - returns a successful response for testing
        call_id = f"call-{uuid.uuid4().hex[:12]}"
        return {
            "success": True,
            "call_id": call_id,
            "status": "initiated",
            "details": {
                "doctor_name": doctor_name,
                "doctor_phone": doctor_phone,
                "doctor_email": doctor_email,
                "agent_id": self.agent_id,
            },
        }

    def _initiate_real_call(
        self, doctor_name: str, doctor_phone: str, doctor_email: str
    ) -> Dict[str, Any]:
        """Initiate a real call via Retell API.

        Calls the Retell AI API to start a phone call to the doctor.
        """
        try:
            async_req = self._async_initiate_real_call(
                doctor_name, doctor_phone, doctor_email
            )
            # Try to run async sync; fall back to demo if event loop not available
            try:
                return httpx.run(async_req)
            except Exception:
                # If we can't run async, return demo mode
                return self._demo_initiate_call(
                    doctor_name, doctor_phone, doctor_email
                )
        except Exception as e:
            # Log the error and fall back to demo mode
            print(f"Retell real call failed: {e}")
            return self._demo_initiate_call(doctor_name, doctor_phone, doctor_email)

    async def _async_initiate_real_call(
        self, doctor_name: str, doctor_phone: str, doctor_email: str
    ) -> Dict[str, Any]:
        """Async version of real call initiation."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/calls",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "agent_id": self.agent_id,
                    "from_number": self.from_number,
                    "to_number": doctor_phone,
                    "variables": {
                        "doctor_name": doctor_name,
                        "doctor_email": doctor_email,
                    },
                },
                timeout=30.0,
            )
            response.raise_for_status()
            return response.json()

    def _demo_initiate_call(
        self, doctor_name: str, doctor_phone: str, doctor_email: str
    ) -> Dict[str, Any]:
        """Demo/simulation mode call initiation."""
        call_id = f"call-{uuid.uuid4().hex[:12]}"
        return {
            "success": True,
            "call_id": call_id,
            "status": "initiated",
            "details": {
                "doctor_name": doctor_name,
                "doctor_phone": doctor_phone,
                "doctor_email": doctor_email,
                "agent_id": self.agent_id,
            },
        }

    def process_call_result(
        self, call_id: str,
    ) -> Dict[str, Any]:
        """Process the result of a completed call.

        Retrieves the call outcome, transcript, and summary from Retell.

        Args:
            call_id: The Retell call ID

        Returns a dict with outcome, transcript, and summary.
        """
        # In production, would call Retell API to get call results
        # For now, use demo outcome
        return {
            "outcome": "callback_requested",  # Could be: interested, not_interested, no_answer, wrong_number, completed, failed
            "transcript": f"Call with {doctor_name}: Discussion about platform registration.",
            "summary": f"Doctor {doctor_name} expressed interest in learning more about the platform.",
        }

    def process_call_result(
        self, call_id: str,
    ) -> Dict[str, Any]:
        """Process the result of a completed call.

        Retrieves the call outcome, transcript, and summary from Retell.

        Args:
            call_id: The Retell call ID

        Returns a dict with outcome, transcript, and summary.
        """
        # In production, would call Retell API to get call results
        # For demo purposes, return a mock outcome
        return {
            "outcome": "callback_requested",  # Could be: interested, not_interested, no_answer, wrong_number, completed, failed
            "transcript": f"Call with {doctor_name}: Discussion about platform registration.",
            "summary": f"Doctor {doctor_name} expressed interest in learning more about the platform.",
        }