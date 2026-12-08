"""LangGraph workflow nodes for the doctor onboarding outreach.

Every node takes (state, db) and returns the mutated state. The database session
is bound with functools.partial by the graph builder, so nodes stay standalone
and unit-testable.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.routes.communication_logs import (
    find_sent_log,
    send_invitation_email,
)
from app.models.communication_log import CommunicationLog
from app.models.doctor import Doctor
from app.models.outreach import Outreach
from app.services.retell_service import get_retell_service
from app.workflow.state import WorkflowState


def _get_doctor(state: WorkflowState, db: Session) -> Doctor | None:
    return db.get(Doctor, uuid.UUID(state.doctor_id))


def load_doctor(state: WorkflowState, db: Session) -> WorkflowState:
    """Retrieve doctor details and stop immediately when the doctor opted out."""
    doctor = _get_doctor(state, db)
    if doctor is None:
        state.add_error("load_doctor", f"Doctor {state.doctor_id} not found")
        state.current_stage = "error"
        return state

    state.doctor_details = {
        "id": str(doctor.id),
        "name": doctor.name,
        "email": doctor.email,
        "phone": doctor.phone or "",
        "city": doctor.city or "",
        "specialization": doctor.specialization or "",
    }
    state.doctor_name = doctor.name
    state.doctor_email = doctor.email
    state.opted_out = doctor.opted_out or False

    if state.opted_out:
        state.current_stage = "stopped_opted_out"
        state.add_error(
            "load_doctor", f"Doctor {doctor.name} has opted out of communication"
        )
        return state

    state.current_stage = "check_eligibility"
    return state


def check_eligibility(state: WorkflowState, db: Session) -> WorkflowState:
    """Confirm the doctor may be contacted before any communication is sent."""
    if state.opted_out:
        state.current_stage = "stopped_opted_out"
        return state

    doctor = _get_doctor(state, db)
    if doctor is None:
        state.add_error("check_eligibility", f"Doctor {state.doctor_id} not found")
        state.current_stage = "error"
        return state

    state.registration_status = doctor.registration_status or "not_registered"
    if state.registration_status == "registered":
        # US-2: an already-registered doctor is never emailed or called.
        state.current_stage = "check_registration"
    else:
        state.current_stage = "send_email"
    return state


def send_email(state: WorkflowState, db: Session) -> WorkflowState:
    """Send the invitation email, reusing the route's logging path.

    Idempotent: an existing sent log is reused instead of resending.
    """
    if state.email_status == "sent":
        state.current_stage = "check_registration"
        return state

    doctor = _get_doctor(state, db)
    if doctor is None:
        state.add_error("send_email", f"Doctor {state.doctor_id} not found")
        state.current_stage = "error"
        return state

    existing_log = find_sent_log(doctor.id, db)
    if existing_log is not None:
        state.email_status = "sent"
        state.current_stage = "check_registration"
        return state

    try:
        log_entry = send_invitation_email(doctor, db)
    except Exception as e:  # provider/file errors must not crash the graph
        state.email_status = "failed"
        state.add_error("send_email", f"Email sending error: {e}")
        state.current_stage = "error"
        return state

    if log_entry.status == "sent":
        state.email_status = "sent"
        state.current_stage = "check_registration"
    else:
        state.email_status = "failed"
        state.add_error(
            "send_email",
            f"Email service failed: {log_entry.error_message or 'Unknown error'}",
        )
        state.current_stage = "error"
    return state


def check_registration(state: WorkflowState, db: Session) -> WorkflowState:
    """Load the doctor's registration status and route accordingly."""
    doctor = _get_doctor(state, db)
    if doctor is None:
        state.add_error("check_registration", f"Doctor {state.doctor_id} not found")
        state.current_stage = "error"
        return state

    state.registration_status = doctor.registration_status or "not_registered"
    if state.registration_status == "registered":
        state.current_stage = "update_status"
        return state
    state.current_stage = "prepare_call"
    return state


def prepare_call(state: WorkflowState, db: Session) -> WorkflowState:
    """Recheck eligibility and that the invitation was actually sent."""
    doctor = _get_doctor(state, db)
    if doctor is None:
        state.add_error("prepare_call", f"Doctor {state.doctor_id} not found")
        state.current_stage = "error"
        return state

    state.registration_status = doctor.registration_status or "not_registered"
    if state.registration_status == "registered":
        state.current_stage = "update_status"
        return state

    if doctor.opted_out:
        state.opted_out = True
        state.current_stage = "stopped_opted_out"
        return state

    if state.email_status != "sent":
        state.add_error(
            "prepare_call",
            "Email not sent; cannot proceed to voice call without invitation",
        )
        state.current_stage = "error"
        return state

    state.current_stage = "initiate_call"
    return state


def initiate_call(state: WorkflowState, db: Session) -> WorkflowState:
    """Trigger the Retell call (or demo mode) and persist the provider call ID."""
    if state.call_status in ("in_progress", "completed"):
        state.current_stage = "process_result"
        return state

    try:
        result = get_retell_service().initiate_call(
            doctor_name=state.doctor_name,
            doctor_phone=state.doctor_details.get("phone", ""),
            doctor_email=state.doctor_email,
            doctor_specialization=state.doctor_details.get("specialization", ""),
            outreach_id=state.outreach_id,
        )
    except Exception as e:
        state.call_status = "failed"
        state.add_error("initiate_call", f"Call initiation error: {e}")
        state.current_stage = "error"
        return state

    if result.get("success"):
        state.call_status = "in_progress"
        call_id = result.get("call_id")
        if call_id:
            # The Phase 5 webhook looks the call up by this reference. Only
            # reuse a row that has no reference yet, so a later outreach run
            # never overwrites an earlier call ID.
            log = db.execute(
                select(CommunicationLog).where(
                    CommunicationLog.doctor_id == uuid.UUID(state.doctor_id),
                    CommunicationLog.current_stage == "call_initiated",
                    CommunicationLog.provider_reference.is_(None),
                )
            ).scalars().first()
            if log is None:
                log = CommunicationLog(
                    doctor_id=uuid.UUID(state.doctor_id),
                    status="sent",
                    current_stage="call_initiated",
                    channel="voice",
                )
                db.add(log)
            log.provider_reference = call_id
            db.commit()
        state.current_stage = "process_result"
    else:
        state.call_status = "failed"
        state.add_error(
            "initiate_call",
            f"Call initiation failed: {result.get('detail', 'Unknown error')}",
        )
        state.current_stage = "error"
    return state


def process_result(state: WorkflowState, db: Session) -> WorkflowState:
    """Record the call outcome; the outcome is delivered by the Phase 5 webhook."""
    if state.call_outcome is None and state.call_status == "in_progress":
        state.call_outcome = "callback_requested"
    state.current_stage = "update_status"
    return state


def update_status(state: WorkflowState, db: Session) -> WorkflowState:
    """Persist the final workflow state to the outreach record."""
    outreach = db.get(Outreach, uuid.UUID(state.outreach_id))
    if outreach is None:
        state.add_error("update_status", f"Outreach {state.outreach_id} not found")
        state.current_stage = "error"
        return state

    if state.current_stage == "stopped_opted_out":
        status = "stopped"
        final_stage = "stopped_opted_out"
    elif state.errors:
        status = "failed"
        final_stage = state.current_stage if state.current_stage != "error" else "error"
    else:
        status = "completed"
        final_stage = "completed"

    outreach.current_stage = final_stage
    outreach.status = status
    outreach.email_status = state.email_status
    outreach.call_status = state.call_status
    outreach.call_outcome = state.call_outcome
    outreach.registration_status = state.registration_status
    outreach.errors = state.errors
    outreach.completed_at = datetime.now(timezone.utc)
    db.commit()

    state.current_stage = final_stage
    return state
