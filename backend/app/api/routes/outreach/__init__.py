"""Outreach API routes for the doctor onboarding workflow."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import require_api_key
from app.database.session import get_db
from app.models.doctor import Doctor
from app.models.outreach import Outreach
from app.schemas.outreach import OutreachRead
from app.workflow.workflow import get_outreach, start_outreach

router = APIRouter(prefix="/outreach", tags=["outreach"])

TERMINAL_STATUSES = ("completed", "failed", "stopped")


@router.post(
    "/{doctor_id}/start",
    response_model=OutreachRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_api_key)],
)
def start_outreach_endpoint(doctor_id: uuid.UUID, db: Session = Depends(get_db)):
    """Run the onboarding workflow for a doctor.

    - 404 when the doctor does not exist
    - 409 while a non-terminal outreach already exists for this doctor
    """
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found"
        )

    active = db.execute(
        select(Outreach)
        .where(
            Outreach.doctor_id == doctor_id,
            Outreach.status.notin_(TERMINAL_STATUSES),
        )
        .limit(1)
    ).scalar_one_or_none()
    if active is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An active outreach already exists for this doctor",
        )

    return start_outreach(doctor_id, db)


@router.get("/{outreach_id}", response_model=OutreachRead)
def get_outreach_endpoint(outreach_id: uuid.UUID, db: Session = Depends(get_db)):
    """Return the persisted workflow state for one outreach run."""
    outreach = get_outreach(outreach_id, db)
    if outreach is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Outreach record not found"
        )
    return outreach
