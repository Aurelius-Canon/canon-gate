"""
This module defines the core data structures for observing and recording
Runtime Protocol sessions.
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
import datetime
import uuid

class TimelineEvent(BaseModel):
    """
    Represents a single, observable event in the lifecycle of a Runtime Session.
    """
    stage: str = Field(..., description="The specific stage of the Runtime Protocol.")
    status: str = Field(..., description="The outcome of the stage (e.g., 'success', 'failure', 'in_progress').")
    timestamp: str = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(),
                           description="The ISO 8601 timestamp of when the event occurred.")
    details: Optional[Dict[str, Any]] = Field(None, description="Optional dictionary for additional context-specific details.")

class RuntimeSession(BaseModel):
    """
    Represents a complete, end-to-end execution of the Runtime Protocol.

    This object is created and owned by the Runtime Host, which orchestrates the
    protocol and records its lifecycle. It serves as the canonical record for
    observability.
    """
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()),
                            description="A unique identifier for the session.")
    runtime_identifier: str = Field("unknown", description="An identifier for the client runtime (e.g., 'ReferenceRuntimeHost/1.0').")
    runtime_version: Optional[str] = Field(None, description="The version of the client runtime.")
    actor_identifier: Optional[str] = Field(None, description="An optional identifier for the actor/agent operating within the runtime.")
    human_objective: str = Field(..., description="The initial human-provided objective that triggered the session.")
    
    # Contract & Manifest
    runtime_contract_version: Optional[str] = Field(None, description="The version of the Runtime Contract in use.")
    manifest_hash: Optional[str] = Field(None, description="A hash of the manifest retrieved from Canon Gate.")

    # Timestamps
    start_time: str = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(),
                            description="The ISO 8601 timestamp of when the session started.")
    end_time: Optional[str] = Field(None, description="The ISO 8601 timestamp of when the session completed.")
    
    # Core Data
    timeline_events: List[TimelineEvent] = Field([], description="A sequence of events that occurred during the session.")
    final_action_proposal: Optional[Dict[str, Any]] = Field(None, description="The final ActionProposal submitted to Canon Gate.")
    final_gate_decision: Optional[Dict[str, Any]] = Field(None, description="The final GateDecision received from Canon Gate.")
    execution_result: Optional[Dict[str, Any]] = Field(None, description="The result of the adapter execution, if any.")

