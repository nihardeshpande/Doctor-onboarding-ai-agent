import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import require_api_key
from app.database.session import get_db
from app.models.doctor import Doctor
from app.schemas.doctor import DoctorCreate, DoctorRead, DoctorUpdate

router = APIRouter(prefix="/doctors", tags=["doctors"])


@router.get("", response_model=list[DoctorRead])
def list_doctors(
    registration_status: str | None = None,
    opted_out: bool | None = None,
    specialization: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = select(Doctor)
    if registration_status is not None:
        stmt = stmt.where(Doctor.registration_status == registration_status)
    if opted_out is not None:
        stmt = stmt.where(Doctor.opted_out == opted_out)
    if specialization is not None:
        stmt = stmt.where(Doctor.specialization == specialization)
    return db.scalars(stmt).all()


@router.post(
    "",
    response_model=DoctorRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_api_key)],
)
def create_doctor(payload: DoctorCreate, db: Session = Depends(get_db)):
    doctor = Doctor(**payload.model_dump())
    db.add(doctor)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A doctor with this email already exists",
        )
    db.refresh(doctor)
    return doctor


@router.get("/{doctor_id}", response_model=DoctorRead)
def get_doctor(doctor_id: uuid.UUID, db: Session = Depends(get_db)):
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return doctor


@router.patch(
    "/{doctor_id}",
    response_model=DoctorRead,
    dependencies=[Depends(require_api_key)],
)
def update_doctor(
    doctor_id: uuid.UUID, payload: DoctorUpdate, db: Session = Depends(get_db)
):
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail="Doctor not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(doctor, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A doctor with this email already exists",
        )
    db.refresh(doctor)
    return doctor
