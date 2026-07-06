# demo_ui_routes.py
import re
from fastapi import APIRouter
from pydantic import BaseModel

from canon_gate.core.models import ActionProposal, GateDecision
from canon_gate.core.orchestration import run_execute_flow
from canon_gate.boundary.main import ADAPTER_REGISTRY

router = APIRouter()

# --- Demo LLM Simulator ---

def llm_simulator(text: str) -> ActionProposal:
    """
    A simple, deterministic simulator that converts natural language
    into a structured ActionProposal for the new ScriptAdapter.
    """
    text_lower = text.lower()

    # --- execute_script Scenarios ---

    # Egress block scenario 1: Script is not in the allowlist
    if "shutdown" in text_lower:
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

# --- API Endpoint for the UI ---

class UIInstruction(BaseModel):
    text: str

@router.post("/instruct", response_model=GateDecision)
async def handle_ui_instruction(instruction: UIInstruction):
    """
    This endpoint simulates the full loop for the demo UI.
    """
    # 1. Simulate the LLM generating a proposal
    proposal = llm_simulator(instruction.text)

    # 2. Call the shared orchestration logic
    decision = run_execute_flow(proposal, ADAPTER_REGISTRY, source="demo_ui")
    return decision
