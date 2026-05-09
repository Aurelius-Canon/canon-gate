from __future__ import annotations

from pydantic import BaseModel
from .models import ActionProposal
from .config import ALLOWED_ACTIONS

class ValidationResult(BaseModel):
    allowed: bool
    action: str | None
    errors: list[str]
    passed_checks: list[str]
    failed_checks: list[str]

def validate_policy(proposal: ActionProposal) -> ValidationResult:
    """
    This is the core validation engine.

    In this simplified framework, it performs the most critical check:
    is the proposed action even on the list of allowed actions?

    A future version will iterate through a registry of user-defined
    "policy plugins" to perform more detailed, action-specific validation.
    """
    errors: list[str] = []
    passed_checks: list[str] = []
    failed_checks: list[str] = []

    # 1. The primary and most important check: Is the action allowed at all?
    action_check_name = "action_is_in_allow_list"
    if proposal.action in ALLOWED_ACTIONS:
        passed_checks.append(action_check_name)
    else:
        errors.append(f"Action '{proposal.action}' is not in the configured list of allowed actions.")
        failed_checks.append(action_check_name)

    # 2. (Placeholder for future plugin system)
    # Here, you would loop through registered policy functions that apply
    # to the specific `proposal.action` and run them.
    # For example:
    # for policy_plugin in get_plugins_for_action(proposal.action):
    #     error = policy_plugin(proposal)
    #     if error:
    #         errors.append(error)
    #         failed_checks.append(policy_plugin.__name__)
    #     else:
    #         passed_checks.append(policy_plugin.__name__)

    return ValidationResult(
        allowed=len(errors) == 0,
        action=proposal.action,
        errors=errors,
        passed_checks=passed_checks,
        failed_checks=failed_checks,
    )

def validate_agent_output(proposal: ActionProposal) -> ValidationResult:
    """
    Validates a proposed agent action against configured policies.
    """
    return validate_policy(proposal)
