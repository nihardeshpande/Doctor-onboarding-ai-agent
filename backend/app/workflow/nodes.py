"""LangGraph workflow nodes for the doctor onboarding outreach."""

from __future__ import annotations

import uuid
from typing import Dict, Any, Optional

from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.doctor import Doctor
from app.schemas.doctor import DoctorRead
from app.services.email_service import get_email_service
from app.services.retell_service import get_retell_service
from app.workflow.state import WorkflowState


def load_doctor(state: WorkflowState, db: Session) -> WorkflowState:
    """Load doctor details from the database.

    Node 1: Retrieve doctor details and check opt-out status.
    """
    doctor = db.get(Doctor, state.doctor_id)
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

    # If opted out, stop the workflow immediately
    if state.opted_out:
        state.current_stage = "stopped_opted_out"
        state.add_error(
            "load_doctor", f"Doctor {doctor.name} has opted out of communication"
        )
        return state

    state.current_stage = "check_eligibility"
    return state


def check_eligibility(state: WorkflowState, db: Session) -> WorkflowState:
    """Check if the doctor is eligible for the workflow.

    Node 2: Check opt-out status and workflow eligibility.
    - If opted out (should already be caught by load_doctor, but safety check)
    - If already in an active workflow
    """
    # Safety check: if somehow not marked opted out but should be
    if state.opted_out:
        state.current_stage = "stopped_opted_out"
        state.add_error("check_eligibility", "Doctor opted out during workflow")
        return state

    # Check if there's already an active (non-completed) outreach for this doctor
    # This is a simplified check; in production would query the outreach table
    state.current_stage = "send_email"
    return state


def send_email(state: WorkflowState, db: Session) -> WorkflowState:
    """Send invitation email to the doctor.

    Node 3: Invoke the email service to send an invitation.
    """
    # Check if email was already sent
    if state.email_status == "sent":
        state.current_stage = "check_registration"
        return state

    try:
        email_service = get_email_service()
        result = email_service.send(
            to_email=state.doctor_email,
            subject=f"Invitation to join our healthcare platform, Dr. {state.doctor_name}",
            html_body=f"""<p>Dear Dr. {state.doctor_name},</p>

<p>We invite you to register on our healthcare platform to access patient services.</p>

<p>Please click <a href="https://platform.example.com/register">here</a> to complete your registration.</p>

<p>If you have any questions, please reply to this email.</p>

<p>Best regards,<br/>The Platform Team</p>""",
        )

        # Update email status from service response
        if result.get("status") == "sent":
            state.email_status = "sent"
            state.current_stage = "check_registration"
        else:
            state.email_status = "failed"
            state.add_error(
                "send_email", f"Email service failed: {result.get('detail', 'Unknown error')}"
            )
            state.current_stage = "error"

    except Exception as e:
        state.email_status = "failed"
        state.add_error("send_email", f"Email sending error: {str(e)}")
        state.current_stage = "error"

    return state


def check_registration(state: WorkflowState, db: Session) -> WorkflowState:
    """Check the doctor's registration status.

    Node 4: Retrieve registration status from database.
    - If registered: mark outreach completed (no call needed)
    - If not registered: proceed toward voice follow-up
    """
    # Check registration status from doctor record
    doctor = db.get(Doctor, state.doctor_id)
    if doctor:
        state.registration_status = doctor.registration_status or "not_registered"

    # If registered, mark completed (no call needed)
    if state.registration_status == "registered":
        state.current_stage = "mark_completed"
        return state

    # If not registered, proceed to call preparation
    state.current_stage = "prepare_call"
    return state


def prepare_call(state: WorkflowState, db: Session) -> WorkflowState:
    """Recheck registration and call eligibility before initiating call.

    Node 5: Recheck that the doctor is still eligible for a call.
    - Verify not registered
    - Verify not opted out
    - Verify email was sent
    """
    # Recheck registration status
    doctor = db.get(Doctor, state.doctor_id)
    if doctor:
        state.registration_status = doctor.registration_status or "not_registered"

    # If somehow registered now, skip call
    if state.registration_status == "registered":
        state.current_stage = "mark_completed"
        return state

    # If opted out, stop
    if doctor and (doctor.opted_out or False):
        state.current_stage = "stopped_opted_out"
        state.add_error("prepare_call", "Doctor opted out during workflow")
        return state

    # Verify email was sent before proceeding to call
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
    """Invoke the voice service (Retell AI) to call the doctor.

    Node 6: Trigger a call or supported demo interaction.
    """
    # Check if call already in progress
    if state.call_status == "in_progress":
        state.current_stage = "process_result"
        return state

    try:
        retell_service = get_retell_service()

        # Trigger call (or demo/simulation mode)
        result = retell_service.initiate_call(
            doctor_name=state.doctor_name,
            doctor_phone=state.doctor_details.get("phone", ""),
            doctor_email=state.doctor_email,
        )

        if result.get("success", False):
            state.call_status = "in_progress"
            # Store Retell call ID if available
            if result.get("call_id"):
                # call_id would be stored; for now just note it
                pass
            state.call_outcome = None  # Will be set on completion
            state.current_stage = "process_result"
        else:
            state.call_status = "failed"
            state.add_error(
                "initiate_call",
                f"Call initiation failed: {result.get('detail', 'Unknown error')}",
            )
            state.current_stage = "error"

    except ImportError:
        # Retell service not yet implemented - use demo mode
        state.call_status = "in_progress"
        state.call_outcome = "callback_requested"  # Demo outcome
        state.add_error(
            "initiate_call",
            "Retell service not available; using demo mode",
        )
        state.current_stage = "process_result"
    except Exception as e:
        state.call_status = "failed"
        state.add_error(
            "initiate_call",
            f"Call initiation error: {str(e)}",
        )
        state.current_stage = "error"

    return state


def process_result(state: WorkflowState, db: Session) -> WorkflowState:
    """Process the call outcome and update workflow state.

    Node 7: Process the call result from Retell webhook or demo.
    """
    # If we have a call outcome, record it
    if state.call_outcome:
        # Update the call outcome - this would typically come from the webhook
        # For now, we just record that processing happened
        pass

    # Mark the workflow as completed
    state.current_stage = "update_status"
    return state


def update_status(state: WorkflowState, db: Session) -> WorkflowState:
    """Persist the final workflow state to the database.

    Node 8: Save the workflow progress to the outreach record.
    """
    from app.main import app

    try:
        # Determine final status based on where we ended
        if state.registration_status == "registered":
            final_status = "completed"
            # Doctor is registered, no call needed
            doctor = db.get(Doctor, state.doctor_id)
            if doctor:
                doctor.registration_status = "registered"
                db.commit()
        elif state.opted_out:
            final_status = "completed"
            # Doctor opted out - record opt-out
            doctor = db.get(Doctor, state.doctor_id)
            if doctor:
                doctor.opted_out = True
                doctor.registration_status = "not_registered"
                db.commit()
        elif state.email_status == "failed":
            final_status = "failed"
        elif state.call_status == "failed":
            final_status = "failed"
        else:
            final_status = "completed"

        state.current_stage = "completed"

    except Exception as e:
        state.add_error("update_status", f"Failed to persist status: {str(e)}")
        state.current_stage = "error"

    return state