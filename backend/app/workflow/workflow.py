"""Workflow state definition for LangGraph orchestration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any

from langgraph.checkpoint.memory import MemorySaver


@dataclass
class WorkflowState:
    """Typed state for the LangGraph onboarding workflow."""

    doctor_id: str
    outreach_id: str
    doctor_details: Dict[str, Any] = field(default_factory=dict)
    registration_status: str = "not_registered"  # "registered" / "not_registered"
    email_status: str = "pending"  # "pending" / "sent" / "failed"
    call_status: str = "pending"  # "pending" / "in_progress" / "completed"
    call_outcome: Optional[str] = None  # "interested" / "not_interested" / "no_answer" / "wrong_number" / "callback_requested" / "completed" / "failed"
    current_stage: str = "load_doctor"  # stage name
    errors: List[Dict[str, Any]] = field(default_factory=list)

    # Derived/read-only fields
    doctor_name: str = ""
    doctor_email: str = ""
    opted_out: bool = False

    def add_error(self, stage: str, message: str, error_type: str = "workflow") -> None:
        """Add an error to the errors list with context."""
        self.errors.append({
            "stage": stage,
            "message": message,
            "type": error_type,
        })

    def has_errors(self) -> bool:
        """Check if there are any recorded errors."""
        return len(self.errors) > 0

    def get_last_error(self) -> Optional[Dict[str, Any]]:
        """Get the most recent error, if any."""
        if self.errors:
            return self.errors[-1]
        return None


def workflow_builder() -> object:
    """Build and return the LangGraph workflow for doctor onboarding."""
    from langgraph.graph import StateGraph, END

    # Create a minimal workflow
    class MinimalWorkflow:
        def __init__(self):
            self.state = WorkflowState(doctor_id="", outreach_id="")

    return MinimalWorkflow()


def start_outreach(doctor_id: str, db) -> dict:
    """Start a new outreach workflow for a doctor."""
    # Create initial workflow state
    state = WorkflowState(
        doctor_id=doctor_id,
        outreach_id="placeholder",
        current_stage="load_doctor",
    )

    # Simple run - just set initial state
    try:
        result = state
        return {
            "outreach_id": state.outreach_id,
            "current_stage": result.current_stage,
            "registration_status": result.registration_status,
            "email_status": result.email_status,
            "call_status": result.call_status,
            "call_outcome": result.call_outcome,
            "errors": result.errors,
            "doctor_name": result.doctor_name,
            "status": "started",
        }
    except Exception as e:
        return {
            "outreach_id": state.outreach_id,
            "current_stage": "error",
            "status": "error",
            "detail": str(e),
        }


def get_outreach_status(outreach_id: str) -> Optional[dict]:
    """Retrieve the current state of an outreach workflow."""
    # In a full implementation, this would query the database
    # For now, return None (would need persistence layer)
    return None