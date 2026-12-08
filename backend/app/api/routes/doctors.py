"""Doctor management API routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.doctor import Doctor
from app.schemas.doctor import DoctorCreate, DoctorRead

router = APIRouter(prefix="/doctors", tags=["doctors"])


@router.post(
    "",
    response_model=DoctorRead,
    status_code=201,
    summary="Create a new doctor",
)
def create_doctor(
    payload: DoctorCreate,
    db: Session = Depends(get_db),
) -> DoctorRead:
    """Create a new doctor record.

    - **name**: Doctor's full name
    - **email**: Doctor's email address (must be unique)
    - **city**: Doctor's city (optional)
    - **specialization**: Medical specialization (optional)
    - **registration_status**: Registration status (optional, default "not_registered")
    - **opted_out**: Whether the doctor has opted out (optional, default False)

    Returns the created doctor object.
    """
    # Check if a doctor with this email already exists
    existing = db.query(Doctor).filter(Doctor.email == payload.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A doctor with this email already exists",
        )

    doctor = Doctor(
        id=uuid.uuid4(),
        name=payload.name,
        email=payload.email,
        city=payload.city,
        specialization=payload.specialization,
        registration_status=payload.registration_status or "not_registered",
        opted_out=payload.opted_out if payload.opted_out is not None else False,
    )

    db.add(doctor)
    db.commit()
    db.refresh(doctor)

    return doctor


@router.get(
    "",
    response_model=list[DoctorRead],
    summary="List all doctors",
)
def list_doctors(
    db: Session = Depends(get_db),
    registration_status: str | None = None,
) -> list[DoctorRead]:
    """List doctors, optionally filtered by registration status.

    - **registration_status**: Filter by "registered" or "not_registered"
    """
    from sqlalchemy import select

    query = select(Doctor)

    if registration_status == "registered":
        query = query.filter(Doctor.registration_status == "registered")
    elif registration_status == "not_registered":
        query = query.filter(Doctor.registration_status == "not_registered")

    result = db.execute(query)
    return result.scalars().all()


@router.get(
    "/{doctor_id}",
    response_model=DoctorRead,
    summary="Get a specific doctor",
)
def get_doctor(
    doctor_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> DoctorRead:
    """Get a doctor by UUID.

    Returns 404 if the doctor is not found.
    """
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    return doctor