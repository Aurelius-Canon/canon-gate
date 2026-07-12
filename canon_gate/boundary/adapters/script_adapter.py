# canon_gate/boundary/adapters/script_adapter.py
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

from pydantic import BaseModel, Field, ValidationError

from canon_gate.core.adapters import BaseAdapter
from canon_gate.core.config import SCRIPT_ADAPTER_ALLOWED_SCRIPTS
from canon_gate.core.models import (
    ActionProposal,
    ActionRejected,
    AdapterAction,
    AdapterManifest,
)

# The base path to the directory where the scripts are stored
SCRIPT_DIRECTORY = Path(__file__).parent.parent.parent.parent / "scripts"


# 1. Define the parameter schema for the adapter's action
class ScriptAdapterParameters(BaseModel):
    script_name: str = Field(
        ..., description="The name of the script to execute (without the .py extension)."
    )
    script_args: list[str] = Field(
        default=[], description="A list of arguments to pass to the script."
    )


class ScriptAdapter(BaseAdapter):
    """
    An adapter for executing predefined python scripts from the /scripts directory.
    """

    # 2. Implement get_manifest to make the adapter self-describing
    def get_manifest(self) -> AdapterManifest:
        """Returns the manifest describing the adapter's capabilities."""
        return AdapterManifest(
            adapter_name="execute_script_adapter",
            actions=[
                AdapterAction.from_pydantic_model(
                    name="execute_script",
                    description="Executes a predefined system script.",
                    model=ScriptAdapterParameters,
                )
            ],
        )

    # 3. Refactor execute to use the parameter schema
    def execute(self, proposal: ActionProposal) -> Dict[str, Any]:
        """
        Executes a script after performing Egress validation.
        """
        try:
            params = ScriptAdapterParameters.model_validate(proposal.parameters)
        except ValidationError as e:
            raise ActionRejected(f"Egress validation failed: Invalid parameters: {e}")

        # Egress Validation: Policy check
        if params.script_name not in SCRIPT_ADAPTER_ALLOWED_SCRIPTS:
            raise ActionRejected(
                f"Egress validation failed: Script '{params.script_name}' is not in the list of allowed scripts."
            )

        script_path = SCRIPT_DIRECTORY / f"{params.script_name}.py"

        # Egress Validation: Existence check
        if not script_path.exists():
            raise ActionRejected(
                f"Egress validation failed: Script '{params.script_name}.py' not found at '{script_path}'."
            )

        try:
            # Execution
            command = [sys.executable, str(script_path)] + params.script_args
            completed_process = subprocess.run(
                command,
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
