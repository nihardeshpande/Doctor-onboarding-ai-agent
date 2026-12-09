"""Dashboard data endpoints — Phase 6: Dashboard.

`/stats` aggregates the numbers shown on the overview page; `/activity` is the
chronological communication feed. Both are computed from the database on every
request so the dashboard never shows hardcoded or stale figures.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.communication_log import CommunicationLog
from app.models.doctor import Doctor
from app.models.outreach import Outreach

router = APIRouter(tags=["dashboard"])


class StatsRead(BaseModel):
    total_doctors: int
    registered_doctors: int
    awaiting_registration: int
    emails_sent: int
    calls_completed: int
    active_outreach: int


class ActivityRead(BaseModel):
    id: uuid.UUID
    doctor_id: uuid.UUID
    doctor_name: str
    channel: str
    status: str
    current_stage: str
    outcome: str | None
    provider_reference: str | None
    error_message: str | None
    created_at: datetime


def _count(db: Session, stmt) -> int:
    return db.scalar(select(func.count()).select_from(stmt.subquery())) or 0


@router.get("/stats", response_model=StatsRead)
def get_stats(db: Session = Depends(get_db)):
    """Aggregate counts for the dashboard overview."""
    return StatsRead(
        total_doctors=_count(db, select(Doctor.id)),
        registered_doctors=_count(
            db, select(Doctor.id).where(Doctor.registration_status == "registered")
        ),
        awaiting_registration=_count(
            db,
            select(Doctor.id).where(Doctor.registration_status == "not_registered"),
        ),
        emails_sent=_count(
            db,
            select(CommunicationLog.id).where(
                CommunicationLog.channel == "email",
                CommunicationLog.status == "sent",
            ),
        ),
        calls_completed=_count(
            db,
            select(CommunicationLog.id).where(
                CommunicationLog.channel == "voice",
                CommunicationLog.outcome.is_not(None),
            ),
        ),
        active_outreach=_count(
            db,
            select(Outreach.id).where(
                Outreach.status.notin_(("completed", "failed", "stopped"))
            ),
        ),
    )


@router.get("/activity", response_model=list[ActivityRead])
def get_activity(doctor_id: uuid.UUID | None = None, db: Session = Depends(get_db)):
    """Communication events, newest first, optionally for one doctor."""
    stmt = (
        select(CommunicationLog, Doctor.name)
        .join(Doctor, Doctor.id == CommunicationLog.doctor_id)
        .order_by(CommunicationLog.created_at.desc(), CommunicationLog.id.desc())
    )
    if doctor_id is not None:
        stmt = stmt.where(CommunicationLog.doctor_id == doctor_id)
    rows = db.execute(stmt).all()
    return [
        ActivityRead(
            id=log.id,
            doctor_id=log.doctor_id,
            doctor_name=name,
            channel=log.channel,
            status=log.status,
            current_stage=log.current_stage,
            outcome=log.outcome,
            provider_reference=log.provider_reference,
            error_message=log.error_message,
            created_at=log.created_at,
        )
        for log, name in rows
    ]
