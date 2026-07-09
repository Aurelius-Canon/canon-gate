# canon_gate/core/orchestration.py
from __future__ import annotations
from typing import TYPE_CHECKING

from .policy import validate_agent_output
from .models import ActionProposal, GateDecision, ExecutionResult, ActionRejected

if TYPE_CHECKING:
    from .adapters import BaseAdapter


def run_execute_flow(
    proposal: ActionProposal,
    adapter_registry: dict[str, "BaseAdapter"],
    source: str = "execute"
) -> GateDecision:
    """
    This is the shared orchestration logic for the validate-then-execute flow.
    
    It is a pure function that accepts the adapter registry via dependency injection,
    ensuring the core logic remains decoupled from the boundary's implementation details.

    Args:
        proposal: The action proposed by the agent.
        adapter_registry: A dictionary mapping action names to adapter instances.
        source: A string indicating the origin of the call (e.g., 'execute', 'demo').

    Returns:
        A final GateDecision object with the validation and execution result.
    """
    validation_result = validate_agent_output(proposal)

    if not validation_result.allowed:
        # Ingress validation failed.
        return GateDecision(
            source=source,
            action=validation_result.action,
            proposal=proposal,
            allowed=False,
            errors=validation_result.errors,
            passed_checks=validation_result.passed_checks,
            failed_checks=validation_result.failed_checks,
            execution=None,
        )

    # Ingress validation passed, proceed to find adapter.
    adapter = adapter_registry.get(proposal.action)
    if not adapter:
        error = f"No execution adapter registered for action: '{proposal.action}'"
        return GateDecision(
            source=source,
            action=proposal.action,
            proposal=proposal,
            allowed=False,
            errors=[error],
            passed_checks=validation_result.passed_checks,
            failed_checks=["adapter_found"],
            execution=None,
        )

    # Adapter found, proceed to execution with egress validation.
    try:
        execution_data = adapter.execute(proposal)
        execution_result = ExecutionResult(
            status=execution_data.get("status", "unknown"),
            message=execution_data.get("message", "No message from adapter."),
            data=execution_data,
        )
        return GateDecision(
            source=source,
            action=proposal.action,
            proposal=proposal,
            allowed=True,
            errors=[],
            passed_checks=validation_result.passed_checks + ["adapter_found"],
            failed_checks=[],
            execution=execution_result,
        )
    except ActionRejected as e:
        # Egress validation within the adapter raised a specific rejection.
        error = f"Adapter rejected action '{proposal.action}': {e}"
        return GateDecision(
            source=source,
            action=proposal.action,
            proposal=proposal,
            allowed=False,
            errors=[error],
            passed_checks=validation_result.passed_checks,
            failed_checks=["adapter_egress_validation"],
            execution=None,
        )
    except Exception as e:
        # A generic, unexpected error occurred during execution.
        error = f"Adapter execution failed for action '{proposal.action}': {e}"
        return GateDecision(
            source=source,
            action=proposal.action,
            proposal=proposal,
            allowed=False,
            errors=[error],
            passed_checks=validation_result.passed_checks,
            failed_checks=["adapter_execution"],
            execution=None,
        )
