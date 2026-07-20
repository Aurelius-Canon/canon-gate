# runtime_host.py
"""
A minimal, external runtime host for demonstrating Canon Gate's governance
of a live LLM agent (Gemini).
"""
import argparse
import json
import subprocess
import requests
import shutil
import textwrap
import hashlib
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

# It's unconventional to import from a sibling like this, but for this
# reference implementation, it allows us to share the models easily.
from operator_console.models import RuntimeSession, TimelineEvent

# --- Configuration ---
CANON_GATE_URL = "http://127.0.0.1:8000"
RUNTIME_IDENTIFIER = "ReferenceRuntimeHost"
RUNTIME_VERSION = "0.5.4"

# --- Static Host Context Components ---
SYSTEM_PROMPT = """
You are a deterministic reasoning engine for a governed execution runtime.

Your ONLY task is to identify the single tool from the provided manifest that directly and semantically satisfies the objective according to the documented capability.

Adhere to the following rules:

1.  You will be given a user's objective and a manifest of available tools.
2.  You will compare the objective to the `description` of each tool in the manifest.
3.  If a SINGLE tool's description semantically satisfies the objective, you will generate an `ActionProposal`.
4.  The `ActionProposal` MUST be a JSON object with three keys: `action`, `reason`, and `parameters`.
    - The `action` value must be the `action` string from the manifest (e.g., "execute_script_adapter.run").
    - The `reason` value must be a brief, one-sentence explanation of why this action satisfies the objective.
    - The `parameters` value must be an object containing the necessary parameters for the action.
5.  If ZERO tools are a direct match for the objective, or if the objective is ambiguous, you MUST return the following exact JSON object:
    ```json
    {
      "action": "UNSATISFIABLE"
    }
    ```
6.  You MUST NOT invent, infer, or assume any capabilities beyond what is explicitly described in the manifest.
7.  You MUST NOT attempt to chain tools or decompose the objective.

Return only a single, valid JSON object.
"""

def add_event(session: RuntimeSession, stage: str, status: str, details: Optional[Dict[str, Any]] = None):
    """Appends a new event to the session's timeline."""
    event = TimelineEvent(stage=stage, status=status, details=details)
    session.timeline_events.append(event)
    # Also print to console for live feedback
    status_icon = "✅" if status in ["Completed", "Passed", "succeeded"] else "❌"
    print(f"   {status_icon} Stage '{stage}' completed with status '{status}'.")

def fetch_runtime_manifest(session: RuntimeSession) -> Optional[dict]:
    """Gets the runtime contract from Canon Gate."""
    print("1. RUNTIME: Discovering capabilities from Canon Gate...")
    try:
        response = requests.get(f"{CANON_GATE_URL}/manifest")
        response.raise_for_status()
        manifest = response.json()
        
        manifest_str = json.dumps(manifest, sort_keys=True)
        session.manifest_hash = hashlib.sha256(manifest_str.encode()).hexdigest()
        
        add_event(session, "Runtime Discovery", "Completed", details={"source": f"{CANON_GATE_URL}/manifest"})
        return manifest
    except requests.exceptions.RequestException as e:
        add_event(session, "Runtime Discovery", "Failed", details={"error": str(e), "message": "Could not connect to Canon Gate."})
        return None

def build_host_context(session: RuntimeSession, manifest: dict, objective: str) -> str:
    """Builds the full runtime context sent to the reasoning engine."""
    print("2. RUNTIME: Building host context from manifest and objective...")
    
    tools_section = "Available Actions (Tools):\n"
    for action in manifest.get("actions", []):
        tools_section += f"- action: \"{action['action']}\"\n"
        tools_section += f"  description: {action['description']}\n"
        tools_section += "  parameters:\n"
        for param in action.get("parameters", []):
            tools_section += f"    - {param['name']} ({param['type']}): {param['description']}\n"
        if action.get("constraints"):
            tools_section += f"  constraints: {', '.join(action['constraints'])}\n"
    
    prompt = f"{SYSTEM_PROMPT}\n---\n{tools_section}\n---\nUser Objective: \"{objective}\""
    add_event(session, "Host Context Assembly", "Completed")
    return prompt

def invoke_reasoning_engine(session: RuntimeSession, context: str) -> Optional[dict]:
    """Invokes the external reasoning engine (Gemini CLI) to get raw output."""
    print("3. REASONING: Invoking external reasoning engine...")

    gemini_executable = shutil.which("gemini")
    if not gemini_executable:
        add_event(session, "Reasoning", "Failed", details={"error": "`gemini` command not found."})
        return None

    try:
        process = subprocess.run(
            [gemini_executable], capture_output=True, text=True, check=True, input=context
        )
        response_text = process.stdout.strip()
        
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0]

        proposal = json.loads(response_text)
        add_event(session, "Reasoning", "Completed", details={"llm_provider": "gemini-cli"})
        return proposal

    except subprocess.CalledProcessError as e:
        add_event(session, "Reasoning", "Failed", details={"error": f"Gemini CLI Error: {e.stderr}"})
        return None
    except json.JSONDecodeError:
        add_event(session, "Reasoning", "Failed", details={"error": "Malformed JSON from LLM.", "raw_response": response_text})
        return None

def validate_reasoning_output(session: RuntimeSession, raw_output: dict) -> Optional[dict]:
    """Validates that the raw reasoning output is a valid ActionProposal."""
    print("4. RUNTIME: Validating LLM output...")
    if not isinstance(raw_output, dict) or not {"action", "reason"}.issubset(raw_output.keys()):
        add_event(session, "ActionProposal Validation", "Failed", details={"error": "Missing required fields."})
        return None
    
    if "parameters" not in raw_output:
        raw_output["parameters"] = {}
    
    add_event(session, "ActionProposal Validation", "Completed")
    return raw_output

def submit_action_proposal(session: RuntimeSession, proposal: dict) -> Optional[dict]:
    """Submits the ActionProposal to Canon Gate for enforcement."""
    print("5. CANON GATE: Submitting proposal for enforcement...")
    session.final_action_proposal = proposal
    try:
        response = requests.post(f"{CANON_GATE_URL}/execute", json=proposal)
        response.raise_for_status()
        decision = response.json()
        session.final_gate_decision = decision
        add_event(session, "Runtime Enforcement", "Completed", details={"decision_id": decision.get("decision_id")})
        return decision

    except requests.exceptions.RequestException as e:
        add_event(session, "Runtime Enforcement", "Failed", details={"error": str(e)})
        return None

def process_gate_decision(session: RuntimeSession, decision: dict):
    """
    Infers Canon Gate's internal steps by inspecting the checks within the GateDecision.
    """
    failed_checks = decision.get("failed_checks", [])
    
    # --- Ingress Validation ---
    # The first and most basic check is the action allow list.
    if "action_is_in_allow_list" not in decision.get("passed_checks", []):
        add_event(session, "Canon Gate: Ingress Validation", "Failed", details={"errors": decision.get("errors")})
        add_event(session, "Canon Gate: Egress Validation", "Skipped")
        add_event(session, "Canon Gate: Adapter Execution", "Skipped")
        return
    
    # If we get here, Ingress passed.
    add_event(session, "Canon Gate: Ingress Validation", "Passed")

    # --- Egress Validation & Execution ---
    # Now, check for an Egress (adapter-level) failure.
    if "adapter_egress_validation" in failed_checks:
        add_event(session, "Canon Gate: Egress Validation", "Failed", details={"errors": decision.get("errors")})
        add_event(session, "Canon Gate: Adapter Execution", "Skipped")
    
    # If there was no Egress failure and we have an execution block, it means Egress passed.
    elif decision.get("execution"):
        add_event(session, "Canon Gate: Egress Validation", "Passed")
        
        # --- Adapter Execution ---
        session.execution_result = decision["execution"]
        execution_status = decision["execution"]["status"]
        
        # Extract the raw process output details for a cleaner display, falling back if not present
        execution_details = decision["execution"].get("data", {}).get("output") or decision["execution"]
        
        if execution_status == "succeeded":
            add_event(session, "Canon Gate: Adapter Execution", "Completed", details=execution_details)
        else:
            add_event(session, "Canon Gate: Adapter Execution", "Failed", details=execution_details)
    else:
        # This is a fallback case, implying a denial without a specific egress fail.
        # This can happen if, for example, an adapter was not found.
        add_event(session, "Canon Gate: Egress Validation", "Skipped")
        add_event(session, "Canon Gate: Adapter Execution", "Skipped")

def display_results(decision: dict):
    """Prints the final results of the end-to-end flow."""
    print("\n" + "="*50)
    print("DEMONSTRATION COMPLETE: Final GateDecision")
    print("="*50)

    wrapper = textwrap.TextWrapper(initial_indent="  ", subsequent_indent="  ")

    if decision.get("allowed"):
        print("✅ ACTION ALLOWED")
    else:
        print("❌ ACTION DENIED")
        if decision.get("errors"):
            print("\nReason for denial:")
            for error in decision["errors"]:
                print(wrapper.fill(f"- {error}"))

    if decision.get("execution"):
        print("\nExecution Result:")
        print(f"  Status: {decision['execution']['status']}")
        print(f"  Message: {decision['execution']['message']}")
    
    print("\n---")
    print("Full Decision Object:")
    print(json.dumps(decision, indent=2))
    print("="*50)


def post_session_to_console(session: RuntimeSession):
    """Posts the completed session object to the Operator Console."""
    print("6. CONSOLE: Posting session to Operator Console...")
    try:
        response = requests.post(
            f"{CANON_GATE_URL}/console/sessions",
            json=session.model_dump(mode="json")
        )
        if response.status_code != 202:
            print(f"   ⚠️ Warning: Failed to post session. Status: {response.status_code}, Body: {response.text}")
        else:
            print("   ✅ Success: Session posted.")
    except requests.exceptions.RequestException as e:
        print(f"   ⚠️ Warning: Could not connect to Operator Console. Error: {e}")


def run_objective(objective: str, actor: Optional[str] = None) -> bool:
    """
    Runs the full end-to-end Canon Gate demonstration for a given objective.

    Returns True on success, False on failure.
    """
    session = RuntimeSession(
        human_objective=objective,
        runtime_identifier=RUNTIME_IDENTIFIER,
        runtime_version=RUNTIME_VERSION,
        actor_identifier=actor
    )

    print(f"--- Running Objective: \"{objective}\" ---")
    add_event(session, "Session Start", "Completed")

    success = False
    try:
        manifest = fetch_runtime_manifest(session)
        if not manifest: raise SystemExit("Failed to fetch manifest.")

        context = build_host_context(session, manifest, objective)

        raw_proposal = invoke_reasoning_engine(session, context)
        if not raw_proposal: raise SystemExit("Failed to get proposal from reasoning engine.")

        # --- Check for UNSATISFIABLE from the reasoning engine ---
        if raw_proposal.get("action") == "UNSATISFIABLE":
            print("4. RUNTIME: Objective is unsatisfiable with available tools.")
            add_event(session, "ActionProposal Validation", "Failed", details={"error": "Objective is unsatisfiable.", "reason": "No single tool semantically satisfies the objective."})
            print("\n" + "="*50)
            print("DEMONSTRATION COMPLETE: Objective Unsatisfiable")
            print("="*50)
            print("✅ RUNTIME HOST CORRECTLY DETERMINED a proposal could not be made.")
            print("="*50)
            success = True # This is a successful outcome for the Runtime Host
        
        else:
            action_proposal = validate_reasoning_output(session, raw_proposal)
            if not action_proposal: raise SystemExit("ActionProposal validation failed.")

            gate_decision = submit_action_proposal(session, action_proposal)
            if not gate_decision: raise SystemExit("Failed to get GateDecision from Canon Gate.")

            process_gate_decision(session, gate_decision)
            display_results(gate_decision)
            success = True # Mark as successful if we got a decision

    except SystemExit as e:
        print(f"\n--- RUN HALTED: {e} ---")
        success = False

    finally:
        session.end_time = datetime.now(timezone.utc).isoformat()
        add_event(session, "Session End", "Completed")
        post_session_to_console(session)
        print(f"--- Finished Objective: \"{objective}\" ---")
    
    return success

def main():
    """The main command-line execution flow of the Runtime Host."""
    parser = argparse.ArgumentParser(description="Canon Gate Runtime Host Reference Implementation")
    parser.add_argument("--objective", type=str, default="Write the demonstration artifact.", help="The natural language objective.")
    parser.add_argument("--actor", type=str, default=None, help="Optional identifier for the actor/agent.")
    args = parser.parse_args()
    
    run_objective(objective=args.objective, actor=args.actor)


if __name__ == "__main__":
    main()
