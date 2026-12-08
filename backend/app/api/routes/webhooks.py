"""Retell AI webhook — receives call results for follow-up voice calls.

Idempotency is keyed on the provider call ID: `initiate_call` (workflow Phase 4)
stores it in `CommunicationLog.provider_reference`, and once a log row carries an
`outcome` it has already been processed, so repeated events return 200 unchanged.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.models.communication_log import CommunicationLog
from app.models.doctor import Doctor
from app.models.outreach import Outreach
from app.services.retell_service import CALL_OUTCOMES

router = APIRouter(prefix="/webhooks", tags=["retell-webhook"])

# Outcomes that end contact with the doctor (spec 05 §Outcome Processing).
OPT_OUT_OUTCOMES = ("not_interested", "opted_out")
VALID_OUTCOMES = (*CALL_OUTCOMES, "opted_out")

# Retell statuses that mean the call is over and the result is final.
TERMINAL_STATUSES = {
    "ended",
    "call_ended",
    "completed",
    "call_analyzed",
    "analyzed",
    "error",
    "failed",
}


def _error(status_code: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"error": message})


@router.post("/retell")
async def retell_webhook(request: Request, db: Session = Depends(get_db)) -> Any:
    """Process one Retell call event.

    - 400 invalid payload or unknown outcome
    - 401 missing/incorrect secret when RETELL_WEBHOOK_SECRET is configured
    - 404 call not found or no outreach associated with it
    - 200 processed, or already processed (idempotent)
    """
    if settings.retell_webhook_secret:
        if request.headers.get("X-Retell-Secret") != settings.retell_webhook_secret:
            return _error(401, "Invalid webhook signature")

    try:
        payload = await request.json()
    except ValueError:
        return _error(400, "Invalid webhook payload")

    if not isinstance(payload, dict):
        return _error(400, "Invalid webhook payload")

    call_id = payload.get("call_id")
    call_status = payload.get("status")
    if not (isinstance(call_id, str) and call_id and isinstance(call_status, str)):
        return _error(400, "Invalid webhook payload")

    log_entry = (
        db.execute(
            select(CommunicationLog).where(
                CommunicationLog.provider_reference == call_id
            )
        )
        .scalars()
        .first()
    )
    if log_entry is None:
        return _error(404, "Call not found")

    # Already processed: a stored outcome means this call is final.
    if log_entry.outcome is not None:
        return {"success": True}

    outcome = payload.get("outcome")
    if outcome is not None and outcome not in VALID_OUTCOMES:
        return _error(400, "Invalid webhook payload")
    if outcome is None:
        if call_status not in TERMINAL_STATUSES:
            # Call still in progress — nothing to finalize yet.
            return {"success": True}
        outcome = "failed" if call_status in ("error", "failed") else "completed"

    doctor = db.get(Doctor, log_entry.doctor_id)
    if doctor is None:
        return _error(404, "Call not found")

    outreach = (
        db.execute(
            select(Outreach)
            .where(Outreach.doctor_id == doctor.id)
            .order_by(Outreach.created_at.desc())
            .limit(1)
        )
        .scalars()
        .first()
    )
    if outreach is None:
        return _error(404, "No active workflow for this call")

    summary = payload.get("summary") or payload.get("transcript")
    log_entry.outcome = outcome
    log_entry.content_or_summary = summary
    log_entry.current_stage = "call_completed"
    log_entry.status = "completed" if outcome != "failed" else "failed"

    if outcome in OPT_OUT_OUTCOMES:
        doctor.opted_out = True

    outreach.call_status = "failed" if outcome == "failed" else "completed"
    outreach.call_outcome = outcome
    outreach.completed_at = datetime.now(timezone.utc)
    db.commit()

    return {"success": True}
