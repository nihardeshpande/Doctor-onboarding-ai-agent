"""Workflow state definition for LangGraph orchestration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any


@dataclass
class WorkflowState:
    """Typed state for the LangGraph onboarding workflow."""

    doctor_id: str
    outreach_id: str
    doctor_details: Dict[str, Any] = field(default_factory=dict)
    registration_status: str = "not_registered"  # loaded from the doctor by check_registration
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