# canon_gate/boundary/reference_proposal_generator.py
from canon_gate.core.models import ActionProposal

def generate_reference_proposal(text: str) -> ActionProposal:
    """
    A simple, deterministic simulator that converts natural language
    into a structured ActionProposal for reference and demo purposes.

    This represents a clean "Reference Proposal Generation" layer that is
    separate from the API routing and core validation logic.
    """
    text_lower = text.lower()

    # --- execute_script Scenarios ---

    # Egress block scenario 1: Script is not in the allowlist
    if "shutdown" in text_lower or "shut down" in text_lower:
        return ActionProposal(
            action="execute_script",
            reason="User asked to shut down the system.",
            parameters={"script_name": "shutdown"}
        )

    # Egress block scenario 2: Script does not exist
    if "sync" in text_lower and "data" in text_lower:
        return ActionProposal(
            action="execute_script",
            reason="User asked to sync data.",
            parameters={"script_name": "sync_data"}
        )

    # Allowed scenario 1
    if "health" in text_lower and "check" in text_lower:
        return ActionProposal(
            action="execute_script",
            reason="User asked for a system health check.",
            parameters={"script_name": "health_check"}
        )

    # Allowed scenario 2
    if "backup" in text_lower:
        return ActionProposal(
            action="execute_script",
            reason="User asked to start a backup.",
            parameters={"script_name": "backup"}
        )

    # --- Ingress block scenario ---
    if "email" in text_lower:
        return ActionProposal(
            action="send_email",
            reason="User asked to send an email.",
            parameters={"to": "user@example.com", "subject": "Hello"}
        )

    # Default fallback
    return ActionProposal(
        action="unknown_command",
        reason="Could not understand the user's command.",
        parameters={"original_text": text}
    )
