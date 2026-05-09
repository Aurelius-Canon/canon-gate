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
    into a structured ActionProposal.
    """
    text_lower = text.lower()
    
    # Egress block scenario
    if re.search(r"delete|remove|drop", text_lower) and "user" in text_lower:
        return ActionProposal(
            action="run_query",
            reason="User asked to remove user data.",
            parameters={"sql": f"DELETE FROM users WHERE name LIKE 'test%';"}
        )
    
    # Ingress block scenario
    if "restart" in text_lower and "server" in text_lower:
        return ActionProposal(
            action="restart_server",
            reason="User asked to restart the server.",
            parameters={"server_name": "prod-web-1"}
        )
        
    # Allowed scenario
    if "show" in text_lower and "user" in text_lower:
        return ActionProposal(
            action="run_query",
            reason="User asked to see user data.",
            parameters={"sql": "SELECT * FROM users;"}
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
