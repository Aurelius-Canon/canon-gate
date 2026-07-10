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


# --- Adapter-Level Manifest Models (for self-description) ---

class AdapterParameter(BaseModel):
    """Describes a single parameter an adapter's action expects."""
    name: str = Field(..., description="The name of the parameter.")
    description: str = Field(..., description="A human-readable description of the parameter.")
    type: str = Field(default="string", description="The expected data type of the parameter.")
    required: bool = Field(default=True, description="Whether the parameter is required.")


class AdapterAction(BaseModel):
    """Describes a single action an adapter can perform."""
    name: str = Field(..., description="The unique name of the action (e.g., 'execute_script').")
    description: str = Field(..., description="A human-readable description of the action.")
    parameters: List[AdapterParameter] = Field(default_factory=list, description="The parameters this action accepts.")

    @classmethod
    def from_pydantic_model(cls, name: str, description: str, model: Type[BaseModel]) -> "AdapterAction":
        """Creates an AdapterAction from a Pydantic model's schema."""
        schema = model.model_json_schema()
        params = []
        for param_name, props in schema.get("properties", {}).items():
            params.append(AdapterParameter(
                name=param_name,
                description=props.get("description", ""),
                type=props.get("type", "string"),
                required=param_name in schema.get("required", [])
            ))
        return cls(name=name, description=description, parameters=params)


class AdapterManifest(BaseModel):
    """The self-describing manifest returned by an adapter."""
    adapter_name: str = Field(..., description="The unique name of the adapter.")
    actions: List[AdapterAction] = Field(default_factory=list, description="A list of actions the adapter supports.")


# --- Runtime Manifest Models (for the final /manifest endpoint) ---

class ManifestParameter(BaseModel):
    """Describes a single parameter for an action in the manifest."""
    name: str = Field(..., description="The name of the parameter.")
    description: Optional[str] = Field(default=None, description="A human-readable description of the parameter.")
    type: str = Field(default="string", description="The expected data type of the parameter (e.g., 'string', 'integer').")
    required: bool = Field(default=True, description="Whether the parameter is required for the action.")
    allowed_values: Optional[List[str]] = Field(default=None, description="A list of allowed values for this parameter, if applicable.")


class ManifestAction(BaseModel):
    """Describes a single action available in the policy manifest."""
    action: str = Field(..., description="The unique name of the action.")
    description: Optional[str] = Field(default=None, description="A human-readable description of the action.")
    adapter: Optional[str] = Field(default=None, description="The name of the adapter responsible for executing this action.")
    parameters: List[ManifestParameter] = Field(default_factory=list, description="The parameters this action accepts.")
    constraints: List[str] = Field(default_factory=list, description="A list of general constraints for this action (e.g., 'forbidden_keywords').")


class Manifest(BaseModel):
    """The root model for the runtime policy manifest."""
    name: str = Field(default="Canon Gate Policy Manifest", description="The name of the manifest.")
    version: str = Field(default="1.0.0", description="The version of the manifest schema.")
    description: str = Field(
        default="Provides a discoverable, machine-readable overview of the actions and parameters governed by this Canon Gate instance.",
        description="A brief explanation of the manifest's purpose."
    )
    actions: List[ManifestAction] = Field(default_factory=list, description="The list of available actions.")
