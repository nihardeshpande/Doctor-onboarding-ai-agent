"""Communication log routes — Phase 2: Email Outreach."""
from __future__ import annotations

from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.doctor import Doctor
from app.models.communication_log import CommunicationLog
from app.schemas.communication_log import CommunicationLogRead
from app.services.email_service import get_email_service, EmailService
from app.services.email_templates import render_invitation_email

router = APIRouter(prefix="/doctors", tags=["communication"])


@router.post("/{doctor_id}/send-email", response_model=CommunicationLogRead)
def send_email_to_doctor(
    doctor_id: str,
    db: Session = Depends(get_db),
):
    """Send an invitation email to a doctor.

    Triggers email delivery and creates a communication log entry.
    Idempotent: if a sent log already exists for this doctor and stage,
    returns the existing entry.
    """
    # Validate UUID format
    try:
        doctor_uuid = uuid.UUID(doctor_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid doctor ID format",
        )

    # Look up the doctor
    doctor = db.get(Doctor, doctor_uuid)
    if doctor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    # Idempotency check: return existing sent log if one exists for this doctor/stage
    existing_log = (
        db.execute(
            select(CommunicationLog).where(
                CommunicationLog.doctor_id == doctor_uuid,
                CommunicationLog.current_stage == "email_sent",
                CommunicationLog.status == "sent",
            )
        )
        .scalars()
        .first()
    )
    if existing_log is not None:
        return existing_log

    # Build registration link
    from app.core.config import settings

    registration_link = f"{settings.backend_url}/register?doctor_id={doctor_id}"

    # Render email template
    plain_text, html_body = render_invitation_email(
        doctor_name=doctor.name,
        doctor_email=doctor.email,
        registration_link=registration_link,
    )

    # Send email via configured provider
    email_service: EmailService = get_email_service()
    result = email_service.send(
        to_email=doctor.email,
        subject="Invitation: Join our healthcare platform",
        body=plain_text,
        html_body=html_body,
    )

    # Create communication log
    log_entry = CommunicationLog(
        doctor_id=doctor_uuid,
        status=result["status"],
        provider_reference=result.get("reference"),
        error_message=result.get("error"),
        sent_at=datetime.now(timezone.utc),
        current_stage="email_sent",
    )
    db.add(log_entry)
    try:
        db.commit()
        db.refresh(log_entry)
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to persist communication log",
        )

    return log_entry
