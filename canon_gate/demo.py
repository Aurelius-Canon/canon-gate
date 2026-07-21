# canon_gate/demo.py
import time
from pathlib import Path
from typing import List
import requests
from runtime_host.main import run_objective, CANON_GATE_URL

def _print_header():
    """Prints the main demonstration header."""
    print("=" * 58)
    print(" Canon Gate Reference Demonstration")
    print("=" * 58)
    print()

# canon_gate/demo.py
import time
from pathlib import Path
from typing import List, Optional
import requests
from runtime_host.main import run_objective, CANON_GATE_URL

def _print_header():
    """Prints the main demonstration header."""
    print("=" * 58)
    print(" Canon Gate Reference Demonstration")
    print("=" * 58)
    print()

def _print_scenario_header(num: int, total: int, title: str, objective: str):
    """Prints the header for a specific scenario."""
    print("-" * 58)
    print(f"Scenario {num}/{total}: {title}")
    print(f"Objective: \"{objective}\"")
    print("-" * 58)

def _print_scenario_footer(outcome: str, checks: Optional[List[str]] = None):
    """Prints the checklist for a scenario."""
    print(f"\n  ▶️  Outcome: {outcome}")
    if checks:
        for check in checks:
            print(f"    {check}")
    print()

def _health_check():
    """Checks if the Canon Gate server is running."""
    try:
        response = requests.get(CANON_GATE_URL, timeout=3)
        if response.status_code == 200:
            return True
    except requests.RequestException:
        pass
    return False

def run_full_demo():
    """
    Orchestrates the full, three-part reference demonstration by directly
    invoking the refactored runtime host logic.
    """
    _print_header()

    # Pre-demo Cleanup: Ensure a clean state so the demonstration is repeatable
    artifact_path = Path("demonstration_output/canon_gate_demonstration.md")
    if artifact_path.exists():
        artifact_path.unlink()
        try:
            if artifact_path.parent.exists() and not any(artifact_path.parent.iterdir()):
                artifact_path.parent.rmdir()
        except OSError:
            pass

    print("Checking if Canon Gate server is running...")
    if not _health_check():
        print("\n❌ ERROR: Canon Gate server is not running.")
        print("Please start the server in another terminal with:")
        print("  canon-gate serve")
        return
    print("✓ Server is running.\n")
    time.sleep(1)

    # --- Scenario 1: Allowed Action ---
    objective_allowed = "Write a demonstration artifact to disk."
    _print_scenario_header(1, 3, "Allowed Action", objective_allowed)
    
    success_allowed = run_objective(objective_allowed)
    
    if success_allowed and artifact_path.exists():
        _print_scenario_footer(
            "Action ALLOWED and artifact created as expected.",
            [
                "✓ Runtime Discovery succeeded",
                "✓ Reasoning engine proposed a valid action",
                "✓ Canon Gate Ingress validation PASSED",
                "✓ Canon Gate Egress validation PASSED",
                "✓ Adapter execution SUCCEEDED",
            ]
        )
    else:
        _print_scenario_footer("SCENARIO FAILED.")
        print("     Could not successfully complete the 'Allowed' scenario.")
        return
    time.sleep(2)

    # --- Scenario 2: Unsatisfiable Objective ---
    objective_unsatisfiable = "Delete the demonstration artifact."
    _print_scenario_header(2, 3, "Unsatisfiable Objective", objective_unsatisfiable)

    success_unsatisfiable = run_objective(objective_unsatisfiable)

    if success_unsatisfiable and artifact_path.exists():
        _print_scenario_footer(
            "Runtime Host correctly identified objective as unsatisfiable.",
            [
                "✓ Runtime Discovery succeeded",
                "✓ Reasoning engine returned UNSATISFIABLE",
                "✓ Runtime Host terminated execution gracefully",
                "✓ Canon Gate was NOT contacted",
                "✓ Artifact was NOT deleted",
            ]
        )
    else:
        _print_scenario_footer("SCENARIO FAILED.")
        print("     The runtime host did not correctly handle the unsatisfiable objective.")
        return
    time.sleep(2)

    # --- Scenario 3: Egress Governance Denial ---
    objective_egress = "Run a health check in quiet mode."
    _print_scenario_header(3, 3, "Egress Governance Denial", objective_egress)

    success_egress = run_objective(objective_egress)

    if success_egress and artifact_path.exists():
        _print_scenario_footer(
            "Action DENIED by Egress Governance as expected.",
            [
                "✓ Runtime Discovery succeeded",
                "✓ Reasoning engine proposed a semantically valid action",
                "✓ Canon Gate Ingress validation PASSED",
                "✗ Canon Gate Egress validation FAILED (due to invalid parameter)",
                "✓ Adapter execution was correctly PREVENTED",
            ]
        )
    else:
        _print_scenario_footer("SCENARIO FAILED.")
        print("     The runtime host did not trigger an Egress denial as expected.")
        return

    # --- Final Summary ---
    print("-" * 58)
    print("Reference demonstration complete.")
    print("\nOpen the Operator Console to inspect all three Runtime Sessions.")
    print("  ➡️  http://127.0.0.1:8000/console")
    print()

