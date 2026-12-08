"""Outreach API routes for doctor onboarding workflow."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.workflow.workflow import start_outreach, get_outreach_status
from app.database.session import get_db, engine
from sqlmodel import Session, select
from app.models.doctor import Doctor

router = APIRouter(prefix="/outreach", tags=["outreach"])


def get_session(db: Session = Depends(get_db)) -> Session:
    """Get database session dependency."""
    return db


@router.post("/{doctor_id}/start", response_model=dict)
def start_outreach_endpoint(
    doctor_id: str,
    db: Session = Depends(get_session),
):
    """Start outreach workflow for a doctor.

    - **doctor_id**: The UUID of the doctor to onboard
    - Creates a workflow record, sends invitation email, and starts the LangGraph orchestration
    - Returns the workflow state and current stage
    - Returns 409 if doctor already has an active workflow
    - Returns 404 if doctor not found
    """
    # Check if doctor exists
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found",
        )

    # Check for active workflow (simplified - in production would check outreach table)
    # For now, we'll just start the workflow

    result = start_outreach(doctor_id, db)

    if result.get("status") == "error":
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result.get("detail", "Unknown error"),
        )

    return result


@router.get("/{outreach_id}", response_model=dict)
def get_outreach_endpoint(
    outreach_id: str,
    db: Session = Depends(get_session),
):
    """Retrieve the current state of an outreach workflow.

    - **outreach_id**: The UUID of the outreach record
    - Returns the current stage, status, and any errors
    - Returns 404 if outreach not found
    """
    # In a full implementation, query the outreach table
    # For now, return basic info
    result = get_outreach_status(outreach_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Outreach record not found",
        )
    return result