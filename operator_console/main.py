# operator_console/main.py
"""
The backend service for the Operator Console.

This module provides the API endpoints for the Operator Console to observe
Runtime Protocol sessions. It receives completed session data from the
Runtime Host and serves it to the frontend UI.
"""
from fastapi import APIRouter, FastAPI, Request, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import uuid

# --- Data Models ---

class OperatorSession(BaseModel):
    """
    Represents the full, end-to-end lifecycle of a single objective,
    as orchestrated by the Runtime Host.
    """
    session_id: uuid.UUID = Field(..., description="The unique identifier for the session.")
    objective: str = Field(..., description="The initial high-level objective from the user.")
    final_proposal: Optional[Dict[str, Any]] = Field(None, description="The final ActionProposal submitted to Canon Gate.")
    gate_decision: Optional[Dict[str, Any]] = Field(None, description="The final GateDecision received from Canon Gate.")
    status: str = Field("In-Progress", description="The current status of the session (e.g., In-Progress, Denied, Allowed, Failed).")
    start_time: str = Field(..., description="The ISO 8601 timestamp when the session started.")
    end_time: Optional[str] = Field(None, description="The ISO 8601 timestamp when the session ended.")


# --- API Router ---

router = APIRouter()

@router.post("/console/sessions", status_code=202)
async def receive_session(session: OperatorSession, request: Request):
    """
    Receives a completed OperatorSession from a Runtime Host and adds it
    to the in-memory store.
    """
    # In a real application, you might use a proper database.
    # For this reference implementation, we use a simple in-memory list.
    session_store: List[OperatorSession] = request.app.state.operator_sessions

    # Add the new session to the top of the list
    session_store.insert(0, session)

    # Keep only the last 20 sessions to prevent memory bloat
    if len(session_store) > 20:
        session_store.pop()

    return {"status": "session received"}


@router.get("/console/sessions", response_model=List[OperatorSession])
async def get_sessions(request: Request):
    """
    Returns a list of the most recent operator sessions.
    """
    return request.app.state.operator_sessions


@router.get("/console/sessions/{session_id}", response_model=OperatorSession)
async def get_session_by_id(session_id: uuid.UUID, request: Request):
    """
    Returns the full details for a single operator session by its ID.
    """
    session_store: List[OperatorSession] = request.app.state.operator_sessions
    for session in session_store:
        if session.session_id == session_id:
            return session
    raise HTTPException(status_code=404, detail="Session not found")
