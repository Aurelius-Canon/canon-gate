from __future__ import annotations

from functools import wraps
from typing import Any, Callable

from canon_gate.core.models import ActionProposal, GateDecision
from canon_gate.core.policy import validate_agent_output, ValidationResult


def protected_by_canon_gate(action_type: str):
    """
    A decorator to protect a function with Canon Gate's validation.
    """
    def decorator(func: Callable[..., Any]):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 1. Construct the generic ActionProposal from function arguments
            proposal = ActionProposal(
                action=action_type,
                reason=f"Automated call to protected function '{func.__name__}'",
                parameters={
                    "function_name": func.__name__,
                    "function_args": kwargs,
                    # Note: args are ignored in this simple version
                },
            )

            # 2. Validate the proposal
            validation_result = validate_agent_output(proposal)

            # 3. If allowed, execute the original function
            if validation_result.allowed:
                print(f"Canon Gate validated '{proposal.action}'. Executing function.")
                return func(*args, **kwargs)
            else:
                # If not allowed, block execution and return a GateDecision
                print(f"Canon Gate BLOCKED '{proposal.action}'. Reason: {validation_result.errors}")
                
                decision = GateDecision(
                    source="decorator",
                    action=validation_result.action,
                    allowed=validation_result.allowed,
                    errors=validation_result.errors,
                    passed_checks=validation_result.passed_checks,
                    failed_checks=validation_result.failed_checks,
                    execution=None,
                )
                return decision
        return wrapper
    return decorator
