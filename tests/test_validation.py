from fastapi.testclient import TestClient
from canon_gate.boundary.main import app

client = TestClient(app)

def test_validate_allowed_generic_action(monkeypatch):
    """
    Tests that a generic action is allowed when its type is in the ALLOWED_ACTIONS list.
    """
    # Arrange: Set a valid policy for this test
    monkeypatch.setattr("canon_gate.core.policy.ALLOWED_ACTIONS", {"run_query"})

    proposal = {
        "action": "run_query",
        "reason": "To fetch user data for a report.",
        "parameters": {
            "sql": "SELECT * FROM users;"
        }
    }

    # Act
    response = client.post("/validate_output", json=proposal)

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["allowed"] is True
    assert data["errors"] == []
    assert "action_is_in_allow_list" in data["passed_checks"]

def test_validate_blocked_action_type(monkeypatch):
    """
    Tests that an action is blocked if it is not in the list of allowed actions.
    """
    # Arrange: Set a policy that does not allow the proposed action
    monkeypatch.setattr("canon_gate.core.policy.ALLOWED_ACTIONS", {"generate_report"})

    proposal = {
        "action": "run_query",
        "reason": "To fetch user data for a report.",
        "parameters": {
            "sql": "SELECT * FROM users;"
        }
    }

    # Act
    response = client.post("/validate_output", json=proposal)

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["allowed"] is False
    assert "action_is_in_allow_list" in data["failed_checks"]
    assert "is not in the configured list of allowed actions" in data["errors"][0]

def test_validate_structurally_invalid_proposal():
    """
    Tests that a structurally invalid proposal is rejected with a 422 error.
    This is handled by FastAPI/Pydantic before our validation logic.
    """
    # Arrange: Create a proposal with a missing required field (`reason`)
    proposal = {
        "action": "run_query",
        # "reason": "This is missing",
        "parameters": {
            "sql": "SELECT * FROM users;"
        }
    }

    # Act
    response = client.post("/validate_output", json=proposal)

    # Assert
    assert response.status_code == 422
    assert "missing" in response.text
