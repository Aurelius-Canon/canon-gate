# tests/test_runtime_host.py
import pytest
import json
from unittest.mock import patch, MagicMock, call

# The script is now structured with a main() function, so we can import it
import runtime_host.main
from operator_console.models import RuntimeSession

@pytest.fixture
def mock_manifest():
    """Provides a standard mock manifest response."""
    return {"name": "Test Manifest", "actions": []}

@pytest.fixture
def mock_llm_proposal():
    """Provides a standard mock LLM ActionProposal response."""
    return {"action": "execute_script", "reason": "Test reason", "parameters": {"script_name": "health_check"}}

@pytest.fixture
def mock_gate_decision_allowed():
    """Provides a standard mock GateDecision indicating the action is allowed."""
    return {
        "decision_id": "dec-123-allowed",
        "allowed": True,
        "errors": [],
        "passed_checks": ["action_is_in_allow_list", "adapter_found"],
        "failed_checks": [],
        "execution": {
            "status": "succeeded",
            "message": "Script executed successfully.",
            "results": {"exit_code": 0}
        }
    }

@pytest.fixture
def mock_gate_decision_denied():
    """Provides a standard mock GateDecision indicating the action is denied."""
    return {
        "decision_id": "dec-456-denied",
        "allowed": False,
        "errors": ["Policy violation: Script 'fail' is not in the allow-list."],
        "passed_checks": ["action_is_in_allow_list", "adapter_found"],
        "failed_checks": ["adapter_egress_validation"],
        "execution": None
    }


@patch("runtime_host.main.requests.post")
@patch("runtime_host.main.subprocess.run")
@patch("runtime_host.main.requests.get")
@patch("runtime_host.main.shutil.which")
@patch("argparse.ArgumentParser.parse_args")
def test_e2e_flow_allowed(
    mock_parse_args, mock_which, mock_requests_get, mock_subprocess_run, mock_requests_post,
    mock_manifest, mock_llm_proposal, mock_gate_decision_allowed
):
    """
    Tests the full execution flow for an ALLOWED action, verifying the
    final RuntimeSession object and its timeline.
    """
    # --- Mocks Setup ---
    mock_parse_args.return_value = MagicMock(objective="Run a health check.", actor=None)
    mock_which.return_value = "/path/to/gemini"
    
    # Mock for GET /manifest
    mock_get_response = MagicMock()
    mock_get_response.json.return_value = mock_manifest
    mock_requests_get.return_value = mock_get_response

    # Mock for Gemini CLI
    mock_llm_response = MagicMock()
    mock_llm_response.stdout = json.dumps(mock_llm_proposal)
    mock_subprocess_run.return_value = mock_llm_response
    
    # Mocks for POST /execute and POST /console/sessions
    mock_post_execute_response = MagicMock()
    mock_post_execute_response.json.return_value = mock_gate_decision_allowed
    # The first call to post is /execute, the second is /console/sessions
    mock_requests_post.side_effect = [mock_post_execute_response, MagicMock()]

    # --- Execution ---
    runtime_host.main.main()

    # --- Assertions ---
    # Find the call to POST /console/sessions and get the session data
    console_post_call = mock_requests_post.call_args_list[1]
    assert console_post_call.args[0].endswith("/console/sessions")
    session_data = console_post_call.kwargs["json"]
    
    # Validate the session object
    session = RuntimeSession.model_validate(session_data)
    assert session.human_objective == "Run a health check."
    assert session.runtime_identifier == "ReferenceRuntimeHost"
    assert session.manifest_hash is not None
    assert len(session.manifest_hash) == 64 # SHA256

    # Validate the timeline
    timeline = session.timeline_events
    # Expected: Start, Discovery, Context, Reasoning, Validation, Enforcement, Ingress, Egress, Execution, End
    assert len(timeline) == 10
    
    # Check key stages
    assert timeline[0].stage == "Session Start" and timeline[0].status == "Completed"
    assert timeline[1].stage == "Runtime Discovery" and timeline[1].status == "Completed"
    assert timeline[4].stage == "ActionProposal Validation" and timeline[4].status == "Completed"
    assert timeline[5].stage == "Runtime Enforcement" and timeline[5].status == "Completed"
    assert timeline[6].stage == "Canon Gate: Ingress Validation" and timeline[6].status == "Passed"
    assert timeline[7].stage == "Canon Gate: Egress Validation" and timeline[7].status == "Passed"
    assert timeline[8].stage == "Canon Gate: Adapter Execution" and timeline[8].status == "Completed"
    assert timeline[-1].stage == "Session End" and timeline[-1].status == "Completed"
    
    # Final state
    assert session.final_gate_decision == mock_gate_decision_allowed
    assert session.end_time is not None

@patch("runtime_host.main.requests.post")
@patch("runtime_host.main.subprocess.run")
@patch("runtime_host.main.requests.get")
@patch("runtime_host.main.shutil.which")
@patch("argparse.ArgumentParser.parse_args")
def test_e2e_flow_denied(
    mock_parse_args, mock_which, mock_requests_get, mock_subprocess_run, mock_requests_post,
    mock_manifest, mock_llm_proposal, mock_gate_decision_denied
):
    """
    Tests the full execution flow for a DENIED action, verifying the
    timeline correctly reflects the failure at the Ingress stage.
    """
    # --- Mocks Setup ---
    mock_parse_args.return_value = MagicMock(objective="Run a denied script.", actor=None)
    mock_which.return_value = "/path/to/gemini"
    mock_requests_get.return_value = MagicMock(json=lambda: mock_manifest)
    mock_subprocess_run.return_value = MagicMock(stdout=json.dumps(mock_llm_proposal))
    
    mock_post_execute_response = MagicMock()
    mock_post_execute_response.json.return_value = mock_gate_decision_denied
    mock_requests_post.side_effect = [mock_post_execute_response, MagicMock()]

    # --- Execution ---
    runtime_host.main.main()

    # --- Assertions ---
    session_data = mock_requests_post.call_args_list[1].kwargs["json"]
    session = RuntimeSession.model_validate(session_data)

    # Validate timeline for denial
    timeline = {event.stage: event for event in session.timeline_events}
    assert timeline["Session Start"].status == "Completed"
    assert timeline["Runtime Enforcement"].status == "Completed" # The API call succeeded
    
    # Crucially, check the inferred status from the decision
    assert timeline["Canon Gate: Ingress Validation"].status == "Passed"
    
    egress_event = timeline["Canon Gate: Egress Validation"]
    assert egress_event.status == "Failed"
    assert egress_event.details["errors"][0] == "Policy violation: Script 'fail' is not in the allow-list."
    
    # Execution should be skipped
    assert timeline["Canon Gate: Adapter Execution"].status == "Skipped"

    assert session.final_gate_decision == mock_gate_decision_denied
    assert session.execution_result is None


@patch("runtime_host.main.requests.post")
@patch("runtime_host.main.subprocess.run")
@patch("runtime_host.main.requests.get")
@patch("runtime_host.main.shutil.which")
@patch("argparse.ArgumentParser.parse_args")
def test_e2e_flow_unsatisfiable(
    mock_parse_args, mock_which, mock_requests_get, mock_subprocess_run, mock_requests_post,
    mock_manifest
):
    """
    Tests the execution flow when the reasoning engine determines an objective
    is UNSATISFIABLE. It verifies that the Runtime Host terminates execution
    gracefully and does NOT submit an ActionProposal to Canon Gate.
    """
    # --- Mocks Setup ---
    mock_parse_args.return_value = MagicMock(objective="Delete everything.", actor=None)
    mock_which.return_value = "/path/to/gemini"
    mock_requests_get.return_value = MagicMock(json=lambda: mock_manifest)
    
    # Mock LLM returning UNSATISFIABLE
    mock_llm_response = MagicMock()
    mock_llm_response.stdout = json.dumps({"action": "UNSATISFIABLE"})
    mock_subprocess_run.return_value = mock_llm_response
    
    # Mocks for POST. We expect ONLY ONE post call (to the console),
    # because /execute should be bypassed.
    mock_requests_post.return_value = MagicMock()

    # --- Execution ---
    runtime_host.main.main()

    # --- Assertions ---
    # Crucial Assertion: requests.post should have been called exactly ONCE
    # (only for /console/sessions). It should NOT have been called for /execute.
    assert mock_requests_post.call_count == 1
    
    console_post_call = mock_requests_post.call_args_list[0]
    assert console_post_call.args[0].endswith("/console/sessions")
    session_data = console_post_call.kwargs["json"]
    
    session = RuntimeSession.model_validate(session_data)
    assert session.human_objective == "Delete everything."
    assert session.final_gate_decision is None  # No decision from Canon Gate

    # Validate timeline
    timeline = {event.stage: event for event in session.timeline_events}
    assert timeline["Session Start"].status == "Completed"
    assert timeline["Runtime Discovery"].status == "Completed"
    assert timeline["Host Context Assembly"].status == "Completed"
    assert timeline["Reasoning"].status == "Completed"
    
    # The validation step should fail because it was unsatisfiable, which is the expected outcome
    assert timeline["ActionProposal Validation"].status == "Failed"
    assert timeline["ActionProposal Validation"].details["error"] == "Objective is unsatisfiable."
    
    # These stages should NOT exist in the timeline because they were bypassed
    assert "Runtime Enforcement" not in timeline
    assert "Canon Gate: Ingress Validation" not in timeline
    assert "Canon Gate: Egress Validation" not in timeline
    assert "Canon Gate: Adapter Execution" not in timeline
    
    assert timeline["Session End"].status == "Completed"

