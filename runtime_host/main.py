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
import uuid
from datetime import datetime, timezone

# --- Configuration ---
CANON_GATE_URL = "http://127.0.0.1:8000"

# --- Static Host Context Components ---
SYSTEM_PROMPT = """
You are a helpful reasoning engine. Your only job is to choose the correct tool to accomplish the user's objective and generate a single, valid JSON ActionProposal.

You must follow these rules:
1.  You must choose a tool from the provided list of available actions.
2.  You must use the information provided in the "User Objective" to populate the `parameters` for the chosen tool. For example, if the objective is "Create a project summary.", the `script_args` parameter should contain that string.
3.  Your response must contain ONLY a single, valid JSON object.
4.  The JSON object must conform exactly to the ActionProposal schema, as in this example:
    {
      "action": "string",
      "reason": "string",
      "parameters": { "key": "value" }
    }
"""

def fetch_runtime_manifest() -> dict:
    """Gets the runtime contract from Canon Gate."""
    print("1. RUNTIME: Discovering capabilities from Canon Gate...")
    try:
        response = requests.get(f"{CANON_GATE_URL}/manifest")
        response.raise_for_status()
        manifest = response.json()
        print("   ✅ Success: Manifest received.")
        return manifest
    except requests.exceptions.RequestException as e:
        print(f"   ❌ FAILED: Could not connect to Canon Gate at {CANON_GATE_URL}.")
        print(f"      Please ensure the Canon Gate server is running.")
        exit(1)

def build_host_context(manifest: dict, objective: str) -> str:
    """Builds the full runtime context sent to the reasoning engine."""
    print("2. RUNTIME: Building host context from manifest and objective...")
    
    # Dynamically build the tool list from the manifest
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
    print("   ✅ Success: Host context constructed.")
    return prompt

def invoke_reasoning_engine(context: str) -> dict:
    """Invokes the external reasoning engine (Gemini CLI) to get raw output."""
    print("3. REASONING: Invoking external reasoning engine...")

    gemini_executable = shutil.which("gemini")
    if not gemini_executable:
        print("   ❌ FAILED: `gemini` command not found.")
        print("      Please ensure the Gemini CLI is installed and in your PATH.")
        exit(1)

    try:
        # Use Gemini CLI as a separate process
        process = subprocess.run(
            [gemini_executable],
            capture_output=True,
            text=True,
            check=True,
            input=context
        )
        response_text = process.stdout.strip()
        
        # Clean the response to get only the JSON
        # This handles cases where the LLM might still wrap the JSON in markdown
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0]

        print("   ✅ Success: Reasoning engine returned a response.")
        return json.loads(response_text)

    except subprocess.CalledProcessError as e:
        print(f"   ❌ FAILED: Gemini CLI returned an error.")
        print(f"      {e.stderr}")
        exit(1)
    except json.JSONDecodeError:
        print(f"   ❌ FAILED: Reasoning engine returned malformed JSON.")
        print(f"      Raw Response: {response_text}")
        exit(1)
    except FileNotFoundError:
        # This is now less likely thanks to shutil.which, but kept for robustness
        print(f"   ❌ FAILED: `gemini` command not found at '{gemini_executable}'.")
        print(f"      Please ensure the Gemini CLI is installed and in your PATH.")
        exit(1)

def validate_reasoning_output(raw_output: dict) -> dict:
    """
    Validates that the raw reasoning output from the LLM contains
    the required ActionProposal fields before submission.
    """
    print("4. RUNTIME: Validating LLM output against ActionProposal schema...")
    if not isinstance(raw_output, dict):
        print("   ❌ FAILED: Reasoning output is not a JSON object.")
        exit(1)
        
    required_keys = {"action", "reason"}
    if not required_keys.issubset(raw_output.keys()):
        missing = required_keys - raw_output.keys()
        print(f"   ❌ FAILED: Missing required ActionProposal fields: {list(missing)}")
        exit(1)
    
    # Ensure parameters is a dictionary
    if "parameters" not in raw_output:
        raw_output["parameters"] = {}
    elif not isinstance(raw_output["parameters"], dict):
        print("   ❌ FAILED: The 'parameters' field must be a JSON object.")
        exit(1)
        
    print("   ✅ Success: ActionProposal is structurally valid.")
    return raw_output

def submit_action_proposal(proposal: dict) -> dict:
    """Submits the ActionProposal to Canon Gate for enforcement."""
    print("5. CANON GATE: Submitting proposal for enforcement...")
    try:
        response = requests.post(
            f"{CANON_GATE_URL}/execute",
            json=proposal
        )
        response.raise_for_status()
        decision = response.json()
        print("   ✅ Success: GateDecision received.")
        return decision

    except requests.exceptions.RequestException as e:
        print(f"   ❌ FAILED: Could not connect to Canon Gate.")
        print(f"      Error: {e}")
        exit(1)

def display_results(decision: dict):
    """Prints the final results of the end-to-end flow."""
    print("\n" + "="*50)
    print("DEMONSTRATION COMPLETE: Final GateDecision")
    print("="*50)

    # Use textwrap to pretty-print descriptions and messages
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

def post_session_to_console(session_data: dict):
    """Posts the completed session data to the Operator Console's endpoint."""
    print("6. CONSOLE: Posting session to Operator Console...")
    try:
        response = requests.post(
            f"{CANON_GATE_URL}/console/sessions",
            json=session_data
        )
        # We don't want the host to fail if the console is down, so we just log.
        if response.status_code != 202:
            print(f"   ⚠️ Warning: Failed to post session to console. Status: {response.status_code}")
        else:
            print("   ✅ Success: Session posted.")
    except requests.exceptions.RequestException as e:
        print(f"   ⚠️ Warning: Could not connect to Operator Console. Error: {e}")


if __name__ == "__main__":
    # --- Argument Parsing ---
    parser = argparse.ArgumentParser(description="Canon Gate Runtime Host Reference Implementation")
    parser.add_argument(
        "--objective",
        type=str,
        default="Create a project summary.",
        help="The natural language objective for the reasoning engine (LLM) to accomplish."
    )
    args = parser.parse_args()
    objective = args.objective

    # --- Session Initialization ---
    session = {
        "session_id": str(uuid.uuid4()),
        "objective": objective,
        "start_time": datetime.now(timezone.utc).isoformat(),
        "status": "In-Progress",
        "final_proposal": None,
        "gate_decision": None
    }
    
    print("--- Starting Canon Gate End-to-End Demonstration ---")
    print(f"OBJECTIVE: \"{objective}\"")
    print(f"SESSION ID: {session['session_id']}")
    
    # --- Main Execution Block ---
    try:
        # 1. Discover
        manifest = fetch_runtime_manifest()
        
        # 2. Host Context Construction
        context = build_host_context(manifest, objective)
        
        # 3. Reasoning
        raw_proposal = invoke_reasoning_engine(context)
        
        # 4. ActionProposal Validation
        action_proposal = validate_reasoning_output(raw_proposal)
        session["final_proposal"] = action_proposal
        
        # 5. Enforcement Submission
        gate_decision = submit_action_proposal(action_proposal)
        session["gate_decision"] = gate_decision
        session["status"] = "Allowed" if gate_decision.get("allowed") else "Denied"

        # 6. Conclude
        display_results(gate_decision)

    except SystemExit as e:
        # If any step called exit(), mark the session as failed
        session["status"] = "Failed"
        print(f"\n--- SESSION FAILED (Exit Code: {e.code}) ---")
    
    finally:
        # 7. Post to Console
        session["end_time"] = datetime.now(timezone.utc).isoformat()
        post_session_to_console(session)
        print("--- Demonstration Finished ---")
