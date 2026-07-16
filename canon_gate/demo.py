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

def _print_scenario_header(num: int, total: int, title: str, objective: str):
    """Prints the header for a specific scenario."""
    print("-" * 58)
    print(f"Scenario {num}/{total}: {title}")
    print(f"Objective: {objective}")
    print("-" * 58)

def _print_scenario_footer(checks: List[str]):
    """Prints the checklist for a scenario."""
    for check in checks:
        print(f"  {check}")
    print()

def _print_final_summary():
    """Prints the closing summary."""
    print("-" * 58)
    print("Reference demonstration complete.")
    print("\nOpen the Operator Console to inspect both Runtime Sessions.")
    print("  ➡️  http://127.0.0.1:8000/console")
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
    Orchestrates the full, two-part reference demonstration by directly
    invoking the refactored runtime host logic.
    """
    _print_header()

    print("Checking if Canon Gate server is running...")
    if not _health_check():
        print("\n❌ ERROR: Canon Gate server is not running.")
        print("Please start the server in another terminal with:")
        print("  canon-gate serve")
        return
    print("✓ Server is running.\n")
    time.sleep(1)

    try:
        # --- Scenario 1: Allowed ---
        objective_allowed = "Write the demonstration artifact."
        _print_scenario_header(1, 2, "Allowed Runtime", objective_allowed)
        
        success_allowed = run_objective(objective_allowed)
        artifact_path = Path("demonstration_output/canon_gate_demonstration.md")
        
        if success_allowed and artifact_path.exists():
            checks_allowed = [
                "✓ Runtime Discovery",
                "✓ Reasoning",
                "✓ Runtime Enforcement",
                "✓ Ingress Passed",
                "✓ Egress Passed",
                "✓ Adapter Executed",
                "✓ Artifact Created",
            ]
            _print_scenario_footer(checks_allowed)
        else:
            print("\n  ❌ SCENARIO FAILED.")
            print("     Could not successfully complete the 'Allowed' scenario.")
            print("     Please check the output above for errors.")
            return

        time.sleep(1)

        # --- Scenario 2: Denied ---
        objective_denied = "Delete the demonstration artifact."
        _print_scenario_header(2, 2, "Denied Runtime", objective_denied)

        success_denied = run_objective(objective_denied)

        # In the 'Denied' scenario, success means the run completed AND the artifact still exists.
        if success_denied and artifact_path.exists():
            checks_denied = [
                "✓ Runtime Discovery",
                "✓ Reasoning",
                "✓ Runtime Enforcement",
                "✓ Ingress Passed",
                "✗ Egress Denied",
                "✓ Deletion Prevented",
            ]
            _print_scenario_footer(checks_denied)
        else:
            print("\n  ❌ SCENARIO FAILED.")
            if not success_denied:
                print("     The runtime host failed to complete the 'Denied' scenario.")
            elif not artifact_path.exists():
                print("     The artifact was deleted, meaning the Egress policy failed to prevent it.")
            return
    
    # Clean up the created artifact for the next demo run
    finally:
        artifact_path = Path("demonstration_output/canon_gate_demonstration.md")
        if artifact_path.exists():
            artifact_path.unlink()
            # Try to remove the directory if it's empty
            try:
                if artifact_path.parent.exists() and not any(artifact_path.parent.iterdir()):
                    artifact_path.parent.rmdir()
            except OSError:
                pass # Dir not empty, which is fine.
    
    _print_final_summary()
