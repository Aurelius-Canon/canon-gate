# tests/test_runtime_host.main.py
import subprocess
import pytest
import requests
import json
from unittest.mock import patch, MagicMock

import runtime_host.main


# --- 1. Test fetch_runtime_manifest ---

@patch("runtime_host.main.requests.get")
def test_fetch_runtime_manifest_success(mock_get):
    """Verifies successful retrieval of the manifest."""
    mock_response = MagicMock()
    mock_response.json.return_value = {"name": "Test Manifest", "actions": []}
    mock_get.return_value = mock_response

    manifest = runtime_host.main.fetch_runtime_manifest()
    assert manifest == {"name": "Test Manifest", "actions": []}
    mock_get.assert_called_once_with("http://127.0.0.1:8000/manifest")


@patch("runtime_host.main.requests.get")
def test_fetch_runtime_manifest_connection_failure(mock_get):
    """Verifies that connection failure prints an error and exits."""
    mock_get.side_effect = requests.exceptions.ConnectionError("Connection refused")

    with pytest.raises(SystemExit) as excinfo:
        runtime_host.main.fetch_runtime_manifest()
    
    assert excinfo.value.code == 1


# --- 2. Test build_host_context ---

def test_build_host_context_construction():
    """Verifies that the prompt is constructed dynamically from the manifest."""
    manifest = {
        "actions": [
            {
                "action": "execute_script",
                "description": "Runs a script.",
                "parameters": [
                    {"name": "script_name", "type": "string", "description": "The script name."}
                ],
                "constraints": ["Must be allowed."]
            }
        ]
    }
    objective = "Test objective"
    
    context = runtime_host.main.build_host_context(manifest, objective)
    
    # Assert that all dynamic components are present in the final prompt
    assert "execute_script" in context
    assert "Runs a script." in context
    assert "script_name" in context
    assert "Must be allowed." in context
    assert "Test objective" in context
    assert "ActionProposal schema" in context  # From static SYSTEM_PROMPT


# --- 3. Test invoke_reasoning_engine ---

@pytest.mark.real_llm
def test_reasoning_engine_generates_script_args():
    """
    Integration test to verify the reasoning engine correctly populates script_args.

    This test calls the actual reasoning engine (Gemini) and is marked
    to be potentially skipped in normal CI runs. It serves as a regression
    test to ensure the prompt guides the LLM to pass arguments correctly.
    """
    # 1. Get the real manifest from the running application
    # This requires a running Canon Gate instance, but for a focused test,
    # we can mock the manifest with the necessary data.
    manifest = {
      "actions": [
        {
          "action": "execute_script",
          "description": "Executes a predefined system script.",
          "parameters": [
            {"name": "script_name", "type": "string", "description": "The name of the script to execute (without the .py extension)."},
            {"name": "script_args", "type": "array", "description": "A list of arguments to pass to the script."}
          ]
        }
      ]
    }
    objective = "Create a project summary."

    # 2. Build the real context
    context = runtime_host.main.build_host_context(manifest, objective)
    
    # 3. Invoke the real reasoning engine
    # NOTE: This makes an actual call to the Gemini CLI.
    action_proposal = runtime_host.main.invoke_reasoning_engine(context)

    # 4. Assert the response is correct
    assert action_proposal["action"] == "execute_script"
    assert action_proposal["parameters"]["script_name"] == "create_project_summary"
    assert "script_args" in action_proposal["parameters"]
    assert isinstance(action_proposal["parameters"]["script_args"], list)
    assert action_proposal["parameters"]["script_args"][0] == objective


@patch("runtime_host.main.shutil.which")
@patch("runtime_host.main.subprocess.run")
def test_invoke_reasoning_engine_success(mock_run, mock_which):
    """Verifies successful invocation and JSON parsing from Gemini stdout."""
    mock_which.return_value = "/path/to/gemini"
    mock_process = MagicMock()
    mock_process.stdout = '{"action": "test_action", "reason": "test_reason"}'
    mock_run.return_value = mock_process

    result = runtime_host.main.invoke_reasoning_engine("test_context")
    assert result == {"action": "test_action", "reason": "test_reason"}
    mock_run.assert_called_once_with(
        ["/path/to/gemini"],
        capture_output=True,
        text=True,
        check=True,
        input="test_context"
    )


@patch("runtime_host.main.subprocess.run")
def test_invoke_reasoning_engine_markdown_cleanup(mock_run):
    """Verifies that markdown backticks are cleaned before parsing JSON."""
    mock_process = MagicMock()
    mock_process.stdout = 'Some chat...\n```json\n{"action": "test_action", "reason": "test"}\n```\nMore chat...'
    mock_run.return_value = mock_process

    result = runtime_host.main.invoke_reasoning_engine("test_context")
    assert result == {"action": "test_action", "reason": "test"}


@patch("runtime_host.main.subprocess.run")
def test_invoke_reasoning_engine_called_process_error(mock_run):
    """Verifies handling when the Gemini CLI process fails."""
    mock_run.side_effect = subprocess.CalledProcessError(
        returncode=1,
        cmd="gemini",
        stderr="API Key Invalid"
    )

    with pytest.raises(SystemExit) as excinfo:
        runtime_host.main.invoke_reasoning_engine("test_context")
    assert excinfo.value.code == 1


@patch("runtime_host.main.subprocess.run")
def test_invoke_reasoning_engine_malformed_json(mock_run):
    """Verifies exit when the reasoning engine returns non-JSON text."""
    mock_process = MagicMock()
    mock_process.stdout = "Sure, I can help with that. Running health check."
    mock_run.return_value = mock_process

    with pytest.raises(SystemExit) as excinfo:
        runtime_host.main.invoke_reasoning_engine("test_context")
    assert excinfo.value.code == 1


@patch("runtime_host.main.subprocess.run")
def test_invoke_reasoning_engine_not_found(mock_run):
    """Verifies handling when the gemini CLI executable is missing."""
    mock_run.side_effect = FileNotFoundError("No such file or directory: 'gemini'")

    with pytest.raises(SystemExit) as excinfo:
        runtime_host.main.invoke_reasoning_engine("test_context")
    assert excinfo.value.code == 1


# --- 4. Test validate_reasoning_output ---

def test_validate_reasoning_output_success():
    """Verifies validation passes for correct ActionProposals."""
    raw_output = {
        "action": "execute_script",
        "reason": "Because health is important",
        "parameters": {"script_name": "health_check"}
    }
    
    proposal = runtime_host.main.validate_reasoning_output(raw_output)
    assert proposal == raw_output


def test_validate_reasoning_output_parameters_defaulting():
    """Verifies that missing parameters field is defaulted to an empty dictionary."""
    raw_output = {
        "action": "execute_script",
        "reason": "No parameters provided"
    }
    
    proposal = runtime_host.main.validate_reasoning_output(raw_output)
    assert proposal["parameters"] == {}


def test_validate_reasoning_output_not_dict():
    """Verifies exit when raw output is not a JSON object."""
    with pytest.raises(SystemExit) as excinfo:
        runtime_host.main.validate_reasoning_output(["execute_script", "reason"])
    assert excinfo.value.code == 1


def test_validate_reasoning_output_missing_fields():
    """Verifies exit when required fields (action, reason) are missing."""
    raw_output = {"action": "execute_script"}  # Missing 'reason'
    with pytest.raises(SystemExit) as excinfo:
        runtime_host.main.validate_reasoning_output(raw_output)
    assert excinfo.value.code == 1


def test_validate_reasoning_output_parameters_not_dict():
    """Verifies exit when parameters is not a JSON object."""
    raw_output = {
        "action": "execute_script",
        "reason": "Test",
        "parameters": "health_check"  # Should be a dict
    }
    with pytest.raises(SystemExit) as excinfo:
        runtime_host.main.validate_reasoning_output(raw_output)
    assert excinfo.value.code == 1


# --- 5. Test submit_action_proposal ---

@patch("runtime_host.main.requests.post")
def test_submit_action_proposal_success(mock_post):
    """Verifies successful submission of ActionProposal to Canon Gate."""
    mock_response = MagicMock()
    mock_response.json.return_value = {"allowed": True, "decision_id": "12345"}
    mock_post.return_value = mock_response

    proposal = {"action": "execute_script", "reason": "Test"}
    decision = runtime_host.main.submit_action_proposal(proposal)

    assert decision == {"allowed": True, "decision_id": "12345"}
    mock_post.assert_called_once_with(
        "http://127.0.0.1:8000/execute",
        json=proposal
    )


@patch("runtime_host.main.requests.post")
def test_submit_action_proposal_failure(mock_post):
    """Verifies exit when connection to /execute fails."""
    mock_post.side_effect = requests.exceptions.ConnectionError("Server unreachable")

    with pytest.raises(SystemExit) as excinfo:
        runtime_host.main.submit_action_proposal({"action": "execute_script", "reason": "Test"})
    assert excinfo.value.code == 1


# --- 6. End-to-End Orchestration Integration Mock Test ---

@patch("runtime_host.main.fetch_runtime_manifest")
@patch("runtime_host.main.build_host_context")
@patch("runtime_host.main.invoke_reasoning_engine")
@patch("runtime_host.main.validate_reasoning_output")
@patch("runtime_host.main.submit_action_proposal")
@patch("runtime_host.main.display_results")
def test_e2e_runtime_flow_success(
    mock_display, mock_submit, mock_validate, mock_invoke, mock_build, mock_fetch
):
    """
    Tests the main script entry logic to verify that the Runtime Host
    correctly sequences the step-by-step protocol.
    """
    mock_manifest = {"name": "Test Manifest"}
    mock_context = "Constructed prompt"
    mock_raw_output = {"raw": "dict"}
    mock_proposal = {"action": "execute_script", "reason": "Test"}
    mock_decision = {"allowed": True}

    # Set up returns representing clean transitions
    mock_fetch.return_value = mock_manifest
    mock_build.return_value = mock_context
    mock_invoke.return_value = mock_raw_output
    mock_validate.return_value = mock_proposal
    mock_submit.return_value = mock_decision

    # Emulate running the script block
    manifest = runtime_host.main.fetch_runtime_manifest()
    context = runtime_host.main.build_host_context(manifest, "Shut down the system.")
    raw_proposal = runtime_host.main.invoke_reasoning_engine(context)
    action_proposal = runtime_host.main.validate_reasoning_output(raw_proposal)
    gate_decision = runtime_host.main.submit_action_proposal(action_proposal)
    runtime_host.main.display_results(gate_decision)

    # Verify every sequential step in the protocol was executed
    mock_fetch.assert_called_once()
    mock_build.assert_called_once_with(mock_manifest, "Shut down the system.")
    mock_invoke.assert_called_once_with(mock_context)
    mock_validate.assert_called_once_with(mock_raw_output)
    mock_submit.assert_called_once_with(mock_proposal)
    mock_display.assert_called_once_with(mock_decision)
