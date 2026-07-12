import pytest
from fastapi.testclient import TestClient

from canon_gate.boundary.main import create_app


@pytest.fixture(scope="module")
def client() -> TestClient:
    """
    A pytest fixture that sets up a TestClient for the application.
    The TestClient context manager handles the app's lifespan events.
    """
    app = create_app(env="development")
    with TestClient(app) as test_client:
        yield test_client


def test_read_main(client: TestClient):
    """Test the root endpoint in a development environment."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Canon Gate Framework running (Development Mode)",
        "endpoints": ["/sanitize", "/validate_output", "/execute", "/manifest"],
        "demo_endpoints": ["/ui/instruct"],
        "interactive_demo": "/demo_ui",
        "operator_console": "/console",
    }


# --- Tests for /execute endpoint ---


def test_execute_endpoint_success(client: TestClient, monkeypatch):
    """
    Tests the happy path: a valid proposal for an action with a registered adapter.
    """
    monkeypatch.setattr("canon_gate.core.policy.ALLOWED_ACTIONS", {"run_query"})
    proposal = {
        "action": "run_query",
        "reason": "Test reason",
        "parameters": {"query": "SELECT * FROM test;"},  # Changed 'sql' to 'query'
    }
    response = client.post("/execute", json=proposal)
    data = response.json()

    assert response.status_code == 200
    assert data["allowed"] is True
    assert data["execution"]["status"] == "success"
    assert data["proposal"] == proposal


def test_execute_endpoint_denied_by_policy(client: TestClient, monkeypatch):
    """
    Tests that a proposal is denied if the action is not in the policy allow list.
    """
    monkeypatch.setattr("canon_gate.core.policy.ALLOWED_ACTIONS", {"other_action"})
    proposal = {"action": "run_query", "reason": "Test", "parameters": {}}
    response = client.post("/execute", json=proposal)
    data = response.json()

    assert response.status_code == 200
    assert data["allowed"] is False
    assert "is not in the configured list" in data["errors"][0]
    assert data["proposal"] == proposal


def test_execute_endpoint_adapter_not_found(client: TestClient, monkeypatch):
    """
    Tests denial if the action is allowed but no adapter is registered.
    """
    monkeypatch.setattr("canon_gate.core.policy.ALLOWED_ACTIONS", {"generate_report"})
    proposal = {"action": "generate_report", "reason": "Test", "parameters": {}}
    response = client.post("/execute", json=proposal)
    data = response.json()

    assert response.status_code == 200
    assert data["allowed"] is False
    assert "No execution adapter registered" in data["errors"][0]
    assert data["proposal"] == proposal


def test_execute_endpoint_blocked_by_egress_validation(
    client: TestClient, monkeypatch
):
    """
    Tests that an action is blocked by the adapter's own egress validation.
    """
    monkeypatch.setattr("canon_gate.core.policy.ALLOWED_ACTIONS", {"run_query"})
    proposal = {
        "action": "run_query",
        "reason": "Malicious attempt",
        "parameters": {"query": "DROP TABLE users;"},  # Changed 'sql' to 'query'
    }
    response = client.post("/execute", json=proposal)
    data = response.json()

    assert response.status_code == 200
    assert data["allowed"] is False
    assert "Adapter rejected action" in data["errors"][0]
    assert "forbidden keyword: 'drop'" in data["errors"][0]
    assert data["proposal"] == proposal


# --- Tests for /ui/instruct endpoint (New ScriptAdapter flow) ---


def test_instruct_endpoint_allowed_script(client: TestClient):
    """
    Tests the happy path for the ScriptAdapter via the demo UI endpoint.
    """
    response = client.post("/ui/instruct", json={"text": "run health check"})
    data = response.json()

    assert response.status_code == 200
    assert data["allowed"] is True
    assert data["action"] == "execute_script"
    assert data["execution"]["status"] == "succeeded"
    assert "OK: System is healthy" in data["execution"]["message"]
    assert data["proposal"]["action"] == "execute_script"
    assert data["proposal"]["parameters"]["script_name"] == "health_check"


def test_instruct_endpoint_egress_denied_script(client: TestClient):
    """
    Tests that a script not in the Egress allowlist is blocked.
    The 'shutdown' script is intentionally not in adapter_policy.toml.
    """
    response = client.post("/ui/instruct", json={"text": "shut down the system"})
    data = response.json()

    assert response.status_code == 200
    assert data["allowed"] is False
    assert data["action"] == "execute_script"
    assert data["execution"] is None  # Execution is not attempted on Egress failure
    assert "Adapter rejected action" in data["errors"][0]
    assert "'shutdown' is not in the list of allowed scripts" in data["errors"][0]
    assert data["proposal"]["parameters"]["script_name"] == "shutdown"


def test_instruct_endpoint_ingress_denied_action(client: TestClient):
    """
    Tests that an action not in the Ingress policy is blocked.
    'send_email' is not in policy.toml.
    """
    response = client.post("/ui/instruct", json={"text": "send an email to bob"})
    data = response.json()

    assert response.status_code == 200
    assert data["allowed"] is False
    assert data["action"] == "send_email"
    assert data["execution"] is None  # Execution is not attempted
    assert "is not in the configured list of allowed actions" in data["errors"][0]
    assert data["proposal"]["action"] == "send_email"
