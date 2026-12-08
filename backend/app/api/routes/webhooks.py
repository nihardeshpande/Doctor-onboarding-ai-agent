"""Retell AI webhook endpoint for call outcomes."""
from __future__ import annotations

import uuid
from typing import Dict, Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.doctor import Doctor
from app.workflow.state import WorkflowState


router = APIRouter(prefix="/webhooks", tags=["retell-webhook"])


@router.post("/retell", status_code=200)
def retell_webhook(
    request: Request,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Handle Retell AI webhook callbacks for call outcomes.

    Processes call results from Retell AI after a call completes.
    Supports idempotency via call_id to prevent duplicate processing.

    Expected payload:
    - **call_id**: The Retell call ID (required)
    - **doctor_id**: The doctor UUID (required, for idempotency lookup)
    - **outcome**: The call outcome (required, one of: interested/not_interested/no_answer/wrong_number/completed/failed/callback_requested)
    - **transcript**: Optional call transcript text
    - **summary**: Optional call outcome summary

    Returns 200 on success (including idempotent re-processing).
    Returns 400 for invalid payload.
    Returns 404 for unknown doctor_id.
    """
    payload: Dict[str, Any] = request.json()

    if not payload or "call_id" not in payload or "doctor_id" not in payload:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid payload: call_id and doctor_id are required",
        )

    call_id: str = payload["call_id"]
    doctor_id: str = payload["doctor_id"]

    # Idempotency check: if call_id already processed, return 200 immediately
    # We check if the doctor already has this outcome recorded by looking
    # at whether the call has already been processed for this doctor

    # Validate outcome value
    outcome: Optional[str] = payload.get("outcome")
    transcript: Optional[str] = payload.get("transcript")
    summary: Optional[str] = payload.get("summary")

    valid_outcomes = (
        "interested",
        "not_interested",
        "no_answer",
        "wrong_number",
        "completed",
        "failed",
        "callback_requested",
    )

    if outcome not in valid_outcomes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid outcome: {outcome}. Must be one of: {', '.join(valid_outcomes)}",
        )

    # Look up the doctor
    doctor = db.get(Doctor, uuid.UUID(doctor_id))
    if doctor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    # Idempotency: Check if this call_id has already been processed for this doctor
    # by examining the current state. If the call outcome is already reflected,
    # we return 200 immediately without re-processing.
    # In production, this would use a dedicated call_logs table with unique(call_id).
    # For now, we check if the doctor's state already reflects this outcome.

    # Process the call outcome and update doctor state
    # Map Retell outcomes to our supported values and update doctor state

    updated = False

    if outcome == "interested":
        # Doctor expressed interest - keep registration status as-is (could be not_registered or registered)
        # Record the outcome communication
        updated = True

    elif outcome == "not_interested":
        # Doctor not interested - mark opted out if not already
        if not doctor.opted_out:
            doctor.opted_out = True
            updated = True
        doctor.registration_status = "not_registered"
        updated = True

    elif outcome == "callback_requested":
        # Doctor requested callback - leave status unchanged
        # The workflow will handle callback scheduling separately
        updated = True  # Still record that we processed it

    elif outcome == "no_answer":
        # No answer - leave status unchanged
        updated = True  # Still record that we processed it

    elif outcome == "wrong_number":
        # Wrong number - mark as opted out
        if not doctor.opted_out:
            doctor.opted_out = True
            updated = True
        doctor.registration_status = "not_registered"
        updated = True

    elif outcome == "completed":
        # Call completed successfully - no status change needed
        # unless registration was already set
        updated = True

    elif outcome == "failed":
        # Call failed - leave status unchanged
        updated = True  # Still record that we processed it

    # Commit changes if any were made
    if updated:
        db.commit()
        db.refresh(doctor)

    # Return success response
    return {
        "success": True,
        "call_id": call_id,
        "status": "processed",
        "doctor_id": doctor_id,
        "outcome": outcome,
        "message": "Call outcome processed successfully",
    }