# tests/test_script_adapter.py
import os
import pytest
from unittest.mock import patch, MagicMock
from canon_gate.boundary.adapters.script_adapter import ScriptAdapter
from canon_gate.core.models import ActionProposal, ActionRejected

@pytest.fixture
def script_adapter():
    """Provides a fresh instance of the ScriptAdapter for each test."""
    return ScriptAdapter()

def test_execute_script_succeeds(script_adapter):
    """
    Tests that the adapter executes a script successfully, assuming
    it has already been approved by the core Egress validator.
    This test uses a script that has no external dependencies.
    """
    proposal = ActionProposal(
        action="execute_script",
        parameters={"script_name": "write_demonstration_artifact"},
        reason="Test basic script execution",
    )

    response_dict = script_adapter.execute(proposal)

    assert response_dict["status"] == "succeeded"
    assert "Successfully created demonstration artifact" in response_dict["message"]
    assert response_dict["output"]["exit_code"] == 0

def test_execute_missing_parameter_fails(script_adapter):
    """
    Tests that a proposal missing the 'script_name' parameter is rejected
    by the adapter's internal parameter validation.
    """
    proposal = ActionProposal(
        action="execute_script",
        parameters={},  # Missing 'script_name'
        reason="Test missing parameter",
    )

    with pytest.raises(ActionRejected) as excinfo:
        script_adapter.execute(proposal)

    assert "Invalid parameters" in str(excinfo.value)
    assert "Field required" in str(excinfo.value)

def test_execute_nonexistent_script_file_fails(script_adapter):
    """
    Tests that the adapter rejects a script if the file does not exist,
    even if it was approved by policy.
    """
    proposal = ActionProposal(
        action="execute_script",
        parameters={"script_name": "nonexistent_script"},
        reason="Test nonexistent script file",
    )

    with pytest.raises(ActionRejected) as excinfo:
        script_adapter.execute(proposal)
        
    assert "nonexistent_script.py' not found" in str(excinfo.value)

def test_execute_script_with_failure_exit_code(script_adapter):
    """
    Tests that the adapter correctly handles a script that runs but exits
    with a non-zero status code.
    """
    proposal = ActionProposal(
        action="execute_script",
        parameters={"script_name": "fail"},
        reason="Test script failure",
    )

    response_dict = script_adapter.execute(proposal)

    assert response_dict["status"] == "failed"
    assert "ERROR: This script is designed to fail." in response_dict["message"]
    assert response_dict["output"]["exit_code"] == 1

def test_execute_script_with_args(script_adapter):
    """
    Tests that script_args are correctly passed to the subprocess command.
    """
    # Mock the subprocess.run call to inspect its arguments
    with patch("canon_gate.boundary.adapters.script_adapter.subprocess.run") as mock_run:
        mock_process = MagicMock()
        mock_process.returncode = 0
        mock_process.stdout = "OK"
        mock_process.stderr = ""
        mock_run.return_value = mock_process
        
        proposal = ActionProposal(
            action="execute_script",
            parameters={
                "script_name": "health_check",
                "script_args": ["--verbose", "--json"],
            },
            reason="Test with args",
        )

        script_adapter.execute(proposal)

        # Get the actual command that was run
        called_command = mock_run.call_args[0][0]
        
        # Assert that the script path and all arguments are present
        assert called_command[1].endswith("health_check.py")
        assert "--verbose" in called_command
        assert "--json" in called_command
