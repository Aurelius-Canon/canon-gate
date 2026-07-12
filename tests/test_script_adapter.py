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

def test_execute_allowed_script_succeeds(script_adapter, monkeypatch):
    """
    Tests that a script in the allowlist is executed successfully.
    """
    # Mock the policy to allow 'health_check'
    monkeypatch.setattr(
        "canon_gate.boundary.adapters.script_adapter.SCRIPT_ADAPTER_ALLOWED_SCRIPTS",
        {"health_check"},
    )
    proposal = ActionProposal(
        action="execute_script",
        parameters={"script_name": "health_check"},
        reason="Test health check",
    )

    response_dict = script_adapter.execute(proposal)

    assert response_dict["status"] == "succeeded"
    assert "OK: System is healthy." in response_dict["message"]
    assert response_dict["output"]["exit_code"] == 0

def test_execute_disallowed_script_fails(script_adapter, monkeypatch):
    """
    Tests that a script NOT in the allowlist is rejected (Egress validation).
    """
    # Mock the policy to only allow 'backup'
    monkeypatch.setattr(
        "canon_gate.boundary.adapters.script_adapter.SCRIPT_ADAPTER_ALLOWED_SCRIPTS",
        {"backup"},
    )
    proposal = ActionProposal(
        action="execute_script",
        parameters={"script_name": "shutdown"},  # 'shutdown' is not in the mocked policy
        reason="Test disallowed script",
    )

    with pytest.raises(ActionRejected) as excinfo:
        script_adapter.execute(proposal)
    
    assert "Egress validation failed" in str(excinfo.value)
    assert "'shutdown' is not in the list of allowed scripts" in str(excinfo.value)

def test_execute_missing_parameter_fails(script_adapter):
    """
    Tests that a proposal missing the 'script_name' parameter is rejected.
    """
    proposal = ActionProposal(
        action="execute_script",
        parameters={},  # Missing 'script_name'
        reason="Test missing parameter",
    )

    with pytest.raises(ActionRejected) as excinfo:
        script_adapter.execute(proposal)

    assert "Egress validation failed" in str(excinfo.value)
    # Check for the Pydantic validation error message
    assert "Field required" in str(excinfo.value)

def test_execute_nonexistent_script_file_fails(script_adapter, monkeypatch):
    """
    Tests that the adapter rejects a script that is allowed by policy but
    the actual script file does not exist on disk.
    """
    # Mock the policy to allow a script that doesn't exist
    monkeypatch.setattr(
        "canon_gate.boundary.adapters.script_adapter.SCRIPT_ADAPTER_ALLOWED_SCRIPTS",
        {"nonexistent_script"},
    )
    proposal = ActionProposal(
        action="execute_script",
        parameters={"script_name": "nonexistent_script"},
        reason="Test nonexistent script file",
    )

    with pytest.raises(ActionRejected) as excinfo:
        script_adapter.execute(proposal)
        
    assert "Egress validation failed" in str(excinfo.value)
    assert "nonexistent_script.py' not found" in str(excinfo.value)

def test_execute_script_with_failure_exit_code(script_adapter, monkeypatch):
    """
    Tests that the adapter correctly handles a script that runs but exits
    with a non-zero status code.
    """
    monkeypatch.setattr(
        "canon_gate.boundary.adapters.script_adapter.SCRIPT_ADAPTER_ALLOWED_SCRIPTS",
        {"fail"},
    )
    proposal = ActionProposal(
        action="execute_script",
        parameters={"script_name": "fail"},
        reason="Test script failure",
    )

    response_dict = script_adapter.execute(proposal)

    assert response_dict["status"] == "failed"
    assert "ERROR: This script is designed to fail." in response_dict["message"]
    assert response_dict["output"]["exit_code"] == 1


def test_execute_script_with_args(script_adapter, monkeypatch):
    """
    Tests that script_args are correctly passed to the subprocess command.
    """
    monkeypatch.setattr(
        "canon_gate.boundary.adapters.script_adapter.SCRIPT_ADAPTER_ALLOWED_SCRIPTS",
        {"health_check"},
    )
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
        # Use a platform-agnostic way to check the path
        assert called_command[1].endswith("scripts/health_check.py".replace("/", os.path.sep))
        assert called_command[2] == "--verbose"
        assert called_command[3] == "--json"
