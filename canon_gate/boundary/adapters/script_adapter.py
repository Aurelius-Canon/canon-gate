# canon_gate/boundary/adapters/script_adapter.py
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

from canon_gate.core.adapters import BaseAdapter
from canon_gate.core.config import SCRIPT_ADAPTER_ALLOWED_SCRIPTS
from canon_gate.core.models import ActionProposal, ActionRejected

# The base path to the directory where the scripts are stored
SCRIPT_DIRECTORY = Path(__file__).parent.parent.parent.parent / "scripts"


class ScriptAdapter(BaseAdapter):
    """
    An adapter for executing predefined python scripts.
    """

    action_name = "execute_script"

    def execute(self, proposal: ActionProposal) -> Dict[str, Any]:
        """
        Executes a script after performing Egress validation.
        """
        script_name = proposal.parameters.get("script_name")

        # Egress Validation: Parameter check
        if not script_name:
            raise ActionRejected(
                "Egress validation failed: 'script_name' parameter is missing."
            )

        # Egress Validation: Policy check
        if script_name not in SCRIPT_ADAPTER_ALLOWED_SCRIPTS:
            raise ActionRejected(
                f"Egress validation failed: Script '{script_name}' is not in the list of allowed scripts."
            )

        script_path = SCRIPT_DIRECTORY / f"{script_name}.py"

        # Egress Validation: Existence check
        if not script_path.exists():
            raise ActionRejected(
                f"Egress validation failed: Script '{script_name}.py' not found at '{script_path}'."
            )

        try:
            # Execution
            completed_process = subprocess.run(
                [sys.executable, str(script_path)],
                capture_output=True,
                text=True,
                check=False,
            )

            stdout = completed_process.stdout.strip()
            stderr = completed_process.stderr.strip()
            exit_code = completed_process.returncode

            if exit_code == 0:
                return {
                    "status": "succeeded",
                    "message": stdout or "Script executed successfully with no output.",
                    "output": {"stdout": stdout, "stderr": stderr, "exit_code": exit_code},
                }
            else:
                return {
                    "status": "failed",
                    "message": stderr or stdout or f"Script failed with exit code {exit_code}.",
                    "output": {"stdout": stdout, "stderr": stderr, "exit_code": exit_code},
                }

        except Exception as e:
            raise ActionRejected(f"Execution failed: An unexpected error occurred: {str(e)}")
