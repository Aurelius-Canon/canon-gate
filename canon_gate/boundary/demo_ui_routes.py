# demo_ui_routes.py
from typing import Annotated, Dict
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from canon_gate.core.models import GateDecision
from canon_gate.core.orchestration import run_execute_flow
from canon_gate.core.adapters import BaseAdapter
from canon_gate.boundary.main import get_adapter_registry
from .reference_proposal_generator import generate_reference_proposal

router = APIRouter()

# --- API Endpoint for the UI ---


class UIInstruction(BaseModel):
    text: str


@router.post("/instruct", response_model=GateDecision)
async def handle_ui_instruction(
    instruction: UIInstruction,
    adapter_registry: Annotated[Dict, Depends(get_adapter_registry)],
):
    """
    This endpoint simulates the full loop for the demo UI.
    """
    # 1. Call the dedicated proposal generator layer
    proposal = generate_reference_proposal(instruction.text)

    # 2. Call the shared orchestration logic
    decision = run_execute_flow(proposal, adapter_registry, source="demo_ui")
    return decision
