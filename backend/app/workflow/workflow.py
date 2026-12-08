"""LangGraph orchestration for the doctor onboarding outreach.

Every node sets `state.current_stage` to the name of the node it wants next, so a
single conditional edge fans out from every step:

    load_doctor → check_eligibility → send_email → check_registration
      → (registered) update_status → END
      → (not registered) prepare_call → initiate_call → process_result
        → update_status → END

A node that records an error or an opt-out stop sets a terminal stage; those all
route to update_status, so the outreach row is always persisted.
"""

from __future__ import annotations

import uuid
from functools import partial

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.models.outreach import Outreach
from app.workflow import nodes
from app.workflow.state import WorkflowState

NODE_NAMES = (
    "load_doctor",
    "check_eligibility",
    "send_email",
    "check_registration",
    "prepare_call",
    "initiate_call",
    "process_result",
)

_checkpointer = MemorySaver()


def _route(state: WorkflowState) -> str:
    """Pick the next node from the stage the previous node selected."""
    if state.current_stage in NODE_NAMES:
        return state.current_stage
    return "update_status"


def _routes() -> dict[str, str]:
    """Targets for the conditional edge leaving every node."""
    targets = {name: name for name in NODE_NAMES}
    targets["update_status"] = "update_status"
    # "error" and "stopped_opted_out" both fall through to _route's default.
    return targets


def _build_graph(db: Session):
    graph = StateGraph(WorkflowState)
    for name in (*NODE_NAMES, "update_status"):
        graph.add_node(name, partial(getattr(nodes, name), db=db))

    graph.set_entry_point("load_doctor")
    for name in NODE_NAMES:
        graph.add_conditional_edges(name, _route, _routes())
    graph.add_edge("update_status", END)
    return graph.compile(checkpointer=_checkpointer)


def start_outreach(doctor_id: uuid.UUID, db: Session) -> Outreach:
    """Create the outreach row, run the graph, and return the persisted record."""
    outreach = Outreach(doctor_id=doctor_id, current_stage="started", status="pending")
    db.add(outreach)
    db.commit()
    db.refresh(outreach)

    state = WorkflowState(doctor_id=str(doctor_id), outreach_id=str(outreach.id))
    _build_graph(db).invoke(state, {"configurable": {"thread_id": str(outreach.id)}})

    db.refresh(outreach)
    return outreach


def get_outreach(outreach_id: uuid.UUID, db: Session) -> Outreach | None:
    return db.get(Outreach, outreach_id)
