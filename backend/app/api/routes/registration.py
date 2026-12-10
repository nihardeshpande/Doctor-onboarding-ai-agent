"""Registration tracking endpoint — Phase 3: Registration Tracking."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import require_api_key
from app.database.session import get_db
from app.models.doctor import Doctor
from app.schemas.doctor import DoctorRead
from app.schemas.registration import RegistrationUpdate

router = APIRouter(prefix="/doctors", tags=["registration"])


@router.patch(
    "/{doctor_id}/registration",
    response_model=DoctorRead,
    dependencies=[Depends(require_api_key)],
)
def update_registration_status(
    doctor_id: uuid.UUID,
    payload: RegistrationUpdate,
    db: Session = Depends(get_db),
):
    """Update a doctor's registration status.

    - **doctor_id**: UUID of the doctor to update
    - **registration_status**: must be "registered" or "not_registered"

    Returns the updated doctor object.
    Idempotent: updating to the same value works without error.
    """
    # Look up the doctor
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    # Validate registration_status value
    if payload.registration_status not in ("registered", "not_registered"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid registration status",
        )

    # Update registration status - idempotent: updating to same value works
    doctor.registration_status = payload.registration_status

    db.commit()
    db.refresh(doctor)

    return doctor