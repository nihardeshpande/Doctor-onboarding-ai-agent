"""Communication log routes — Phase 2: Email Outreach."""
from __future__ import annotations

from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import require_api_key
from app.database.session import get_db
from app.models.doctor import Doctor
from app.models.communication_log import CommunicationLog
from app.schemas.communication_log import CommunicationLogRead
from app.services.email_service import get_email_service, EmailService
from app.services.email_templates import render_invitation_email

router = APIRouter(prefix="/doctors", tags=["communication"])


def send_invitation_email(doctor: Doctor, db: Session) -> CommunicationLog:
    """Send the invitation email for a doctor and return the persisted log.

    Shared by the `send-email` endpoint and the workflow's `send_email` node so
    both paths log identically. Caller is responsible for the idempotency check.
    """
    registration_link = f"{settings.backend_url}/register?doctor_id={doctor.id}"
    plain_text, html_body = render_invitation_email(
        doctor_name=doctor.name,
        doctor_email=doctor.email,
        registration_link=registration_link,
    )

    email_service: EmailService = get_email_service()
    result = email_service.send(
        to_email=doctor.email,
        subject="Invitation: Join our healthcare platform",
        body=plain_text,
        html_body=html_body,
    )

    log_entry = CommunicationLog(
        doctor_id=doctor.id,
        status=result["status"],
        provider_reference=result.get("reference"),
        error_message=result.get("detail"),
        sent_at=datetime.now(timezone.utc),
        current_stage="email_sent",
    )
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)
    return log_entry


def find_sent_log(doctor_id: uuid.UUID, db: Session) -> CommunicationLog | None:
    """Return the existing sent email log for a doctor, if any."""
    return (
        db.execute(
            select(CommunicationLog).where(
                CommunicationLog.doctor_id == doctor_id,
                CommunicationLog.current_stage == "email_sent",
                CommunicationLog.status == "sent",
            )
        )
        .scalars()
        .first()
    )


@router.post(
    "/{doctor_id}/send-email",
    response_model=CommunicationLogRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_api_key)],
)
def send_email_to_doctor(doctor_id: str, db: Session = Depends(get_db)):
    """Send an invitation email to a doctor and record the delivery outcome.

    - 422 "Invalid doctor ID format" when the path ID is not a UUID
    - 404 "Doctor not found"
    - Opted-out doctor: no send, a `failed` log is recorded
    - Idempotent: an existing sent log is returned with 200 (first send is 201)
    - Provider failure is recorded as a `failed` log, not a 500
    """
    try:
        doctor_uuid = uuid.UUID(doctor_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid doctor ID format",
        )

    doctor = db.get(Doctor, doctor_uuid)
    if doctor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    existing_log = find_sent_log(doctor_uuid, db)
    if existing_log is not None:
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content=CommunicationLogRead.model_validate(existing_log).model_dump(mode="json"),
        )

    if doctor.opted_out:
        log_entry = CommunicationLog(
            doctor_id=doctor_uuid,
            status="failed",
            provider_reference=None,
            error_message="Doctor has opted out of communication",
            sent_at=datetime.now(timezone.utc),
            current_stage="email_sent",
        )
        db.add(log_entry)
        db.commit()
        db.refresh(log_entry)
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content=CommunicationLogRead.model_validate(log_entry).model_dump(mode="json"),
        )

    try:
        log_entry = send_invitation_email(doctor, db)
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to persist communication log",
        )

    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content=CommunicationLogRead.model_validate(log_entry).model_dump(mode="json"),
    )
