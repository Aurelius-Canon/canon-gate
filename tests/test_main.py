from fastapi.testclient import TestClient
from canon_gate.boundary.main import create_app, register_adapters

# Manually register adapters for the test client
register_adapters()
app = create_app()
client = TestClient(app)

def test_read_main_production():
    """Test the root endpoint in a default (production) environment."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Canon Gate Framework operational.",
        "endpoints": ["/sanitize", "/validate_output", "/execute"],
    }

def test_read_main_development():
    """Test the root endpoint in a development environment."""
    dev_app = create_app(env="development")
    dev_client = TestClient(dev_app)
    response = dev_client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Canon Gate Framework running (Development Mode)",
        "endpoints": ["/sanitize", "/validate_output", "/execute"],
        "demo_endpoints": ["/ui/instruct"],
        "interactive_demo": "/demo_ui",
    }

# --- Tests for /execute endpoint ---

def test_execute_endpoint_success(monkeypatch):
    """
    Tests the happy path: a valid proposal for an action with a registered adapter.
    """
    monkeypatch.setattr("canon_gate.core.policy.ALLOWED_ACTIONS", {"run_query"})
    proposal = {
        "action": "run_query",
        "reason": "Test reason",
        "parameters": {"sql": "SELECT * FROM test;"}
    }
    response = client.post("/execute", json=proposal)
    data = response.json()

    assert response.status_code == 200
    assert data["allowed"] is True
    assert data["execution"]["status"] == "success"

def test_execute_endpoint_denied_by_policy(monkeypatch):
    """
    Tests that a proposal is denied if the action is not in the policy allow list.
    """
    monkeypatch.setattr("canon_gate.core.policy.ALLOWED_ACTIONS", {"other_action"})
    proposal = {"action": "run_query", "reason": "Test"}
    response = client.post("/execute", json=proposal)
    data = response.json()

    assert response.status_code == 200
    assert data["allowed"] is False
    assert "is not in the configured list" in data["errors"][0]

def test_execute_endpoint_adapter_not_found(monkeypatch):
    """
    Tests denial if the action is allowed but no adapter is registered.
    """
    monkeypatch.setattr("canon_gate.core.policy.ALLOWED_ACTIONS", {"generate_report"})
    proposal = {"action": "generate_report", "reason": "Test"}
    response = client.post("/execute", json=proposal)
    data = response.json()

    assert response.status_code == 200
    assert data["allowed"] is False
    assert "No execution adapter registered" in data["errors"][0]

def test_execute_endpoint_blocked_by_egress_validation(monkeypatch):
    """
    Tests that an action is blocked by the adapter's own egress validation.
    """
    monkeypatch.setattr("canon_gate.core.policy.ALLOWED_ACTIONS", {"run_query"})
    proposal = {
        "action": "run_query",
        "reason": "Malicious attempt",
        "parameters": {"sql": "DROP TABLE users;"}
    }
    response = client.post("/execute", json=proposal)
    data = response.json()

    assert response.status_code == 200
    assert data["allowed"] is False
    assert "Egress validation failed" in data["errors"][0]
    assert "forbidden keyword: 'drop'" in data["errors"][0]
