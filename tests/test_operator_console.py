# tests/test_operator_console.py
import pytest
from fastapi.testclient import TestClient
import uuid
from datetime import datetime, timezone

from canon_gate.boundary.main import create_app

@pytest.fixture(scope="module")
def client() -> TestClient:
    """
    Provides a TestClient scoped to the module, which will have a consistent
    in-memory session store for the duration of the tests in this file.
    """
    app = create_app(env="development")
    with TestClient(app) as test_client:
        yield test_client

def test_get_sessions_initially_empty(client: TestClient):
    """Verifies that the session list is initially empty."""
    response = client.get("/console/sessions")
    assert response.status_code == 200
    assert response.json() == []

def test_post_and_get_session(client: TestClient):
    """
    Tests that a session can be posted and then retrieved, and that
    the list is ordered with the newest first.
    """
    session_id_1 = uuid.uuid4()
    session_1 = {
        "session_id": str(session_id_1),
        "objective": "First test objective",
        "start_time": datetime.now(timezone.utc).isoformat(),
        "status": "Allowed",
    }
    
    # Post the first session
    response_post_1 = client.post("/console/sessions", json=session_1)
    assert response_post_1.status_code == 202

    # Verify it's in the list
    response_get_1 = client.get("/console/sessions")
    assert response_get_1.status_code == 200
    sessions = response_get_1.json()
    assert len(sessions) == 1
    assert sessions[0]["objective"] == "First test objective"

    # Post a second session
    session_id_2 = uuid.uuid4()
    session_2 = {
        "session_id": str(session_id_2),
        "objective": "Second test objective",
        "start_time": datetime.now(timezone.utc).isoformat(),
        "status": "Denied",
    }
    response_post_2 = client.post("/console/sessions", json=session_2)
    assert response_post_2.status_code == 202

    # Verify the list now has two, with the newest first
    response_get_2 = client.get("/console/sessions")
    assert response_get_2.status_code == 200
    sessions_2 = response_get_2.json()
    assert len(sessions_2) == 2
    assert sessions_2[0]["objective"] == "Second test objective" # Newest
    assert sessions_2[1]["objective"] == "First test objective" # Oldest

def test_get_session_by_id_success(client: TestClient):
    """Tests retrieving a specific session by its ID."""
    session_id = str(uuid.uuid4())
    session = {
        "session_id": session_id,
        "objective": "Get by ID test",
        "start_time": datetime.now(timezone.utc).isoformat(),
        "status": "Allowed",
    }
    client.post("/console/sessions", json=session)

    response = client.get(f"/console/sessions/{session_id}")
    assert response.status_code == 200
    assert response.json()["objective"] == "Get by ID test"

def test_get_session_by_id_not_found(client: TestClient):
    """Tests that a 404 is returned for a non-existent session ID."""
    non_existent_id = str(uuid.uuid4())
    response = client.get(f"/console/sessions/{non_existent_id}")
    assert response.status_code == 404
