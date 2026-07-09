from __future__ import annotations

from typing import Any, List, Literal, Optional
from datetime import datetime, timezone
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class ActionRejected(Exception):
    """
    Custom exception raised by an adapter when it rejects an action
    during Egress validation.
    """
    pass


class ExecutionResult(BaseModel):
    status: str = Field(..., description="Execution status (e.g. success, error)")
    message: str = Field(..., description="Human-readable execution message")
    data: Optional[Any] = Field(default=None, description="Optional payload")


class GateDecision(BaseModel):
    decision_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source: str = Field(..., description="Source of the decision (e.g., 'validate', 'execute')")
    action: Optional[str] = Field(default=None, description="The type of action being decided upon")
    proposal: Optional[ActionProposal] = Field(default=None, description="The original proposal that was evaluated")
    
    allowed: bool = Field(..., description="Whether the action is allowed")
    errors: List[str] = Field(default_factory=list, description="Validation or policy errors")
    passed_checks: List[str] = Field(
        default_factory=list, description="Policy checks that passed"
    )
    failed_checks: List[str] = Field(
        default_factory=list, description="Policy checks that failed"
    )
    execution: Optional[ExecutionResult] = Field(
        default=None,
        description="Execution result if action was performed",
    )

class ActionProposal(BaseModel):
    """
    This is the structured object the LLM is allowed to propose.
    Canon Gate validates this object before any execution occurs.
    """

    model_config = ConfigDict(extra="forbid")

    action: str = Field(
        ...,
        description="The unique name of the action to be validated.",
    )
    parameters: dict[str, Any] = Field(
        default_factory=dict,
        description="A dictionary of parameters for the action.",
    )
    reason: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="Short explanation for why this action is needed",
    )
