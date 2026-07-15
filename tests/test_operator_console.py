# tests/test_operator_console.py
import pytest
from fastapi.testclient import TestClient
import json
import time
from pathlib import Path
import shutil

from canon_gate.boundary.main import create_app
from operator_console.models import RuntimeSession

@pytest.fixture
def test_sessions_dir(tmp_path: Path) -> Path:
    """Creates a temporary directory for session files for the test."""
    sessions_dir = tmp_path / "sessions"
    sessions_dir.mkdir()
    yield sessions_dir
    shutil.rmtree(sessions_dir)

@pytest.fixture
def client(test_sessions_dir: Path, monkeypatch) -> TestClient:
    """
    Provides a TestClient where the session persistence layer is redirected
    to a temporary directory.
    """
    # Monkeypatch the SESSIONS_DIR constant in the console's main module
    monkeypatch.setattr("operator_console.main.SESSIONS_DIR", test_sessions_dir)
    
    app = create_app(env="development")
    with TestClient(app) as test_client:
        yield test_client

def test_get_sessions_initially_empty(client: TestClient):
    """Verifies that the session list is initially empty."""
    response = client.get("/console/sessions")
    assert response.status_code == 200
    assert response.json() == []

def test_post_session_creates_file(client: TestClient, test_sessions_dir: Path):
    """Tests that posting a session correctly creates a JSON file."""
    session = RuntimeSession(human_objective="Test file creation")
    
    response = client.post("/console/sessions", json=session.model_dump(mode="json"))
    assert response.status_code == 202

    expected_file = test_sessions_dir / f"{session.session_id}.json"
    assert expected_file.exists()
    
    # Verify the content of the file
    content = json.loads(expected_file.read_text())
    assert content["session_id"] == session.session_id
    assert content["human_objective"] == "Test file creation"

def test_get_sessions_by_id(client: TestClient, test_sessions_dir: Path):
    """Tests retrieving a specific session by its ID."""
    session = RuntimeSession(human_objective="Get by ID test")
    (test_sessions_dir / f"{session.session_id}.json").write_text(session.model_dump_json())

    response = client.get(f"/console/sessions/{session.session_id}")
    assert response.status_code == 200
    retrieved_session = response.json()
    assert retrieved_session["session_id"] == session.session_id
    assert retrieved_session["human_objective"] == "Get by ID test"

def test_get_session_by_id_not_found(client: TestClient):
    """Tests that a 404 is returned for a non-existent session ID."""
    response = client.get("/console/sessions/non-existent-id")
    assert response.status_code == 404

def test_get_sessions_sorted_by_mod_time(client: TestClient, test_sessions_dir: Path):
    """
    Tests that GET /console/sessions returns a list of sessions sorted by
    most recently modified.
    """
    # Create sessions in a specific order
    session1 = RuntimeSession(human_objective="first")
    (test_sessions_dir / f"{session1.session_id}.json").write_text(session1.model_dump_json())
    time.sleep(0.01) # ensure modification times are distinct

    session2 = RuntimeSession(human_objective="second")
    (test_sessions_dir / f"{session2.session_id}.json").write_text(session2.model_dump_json())
    time.sleep(0.01)

    session3 = RuntimeSession(human_objective="third")
    (test_sessions_dir / f"{session3.session_id}.json").write_text(session3.model_dump_json())

    # Get the list
    response = client.get("/console/sessions")
    assert response.status_code == 200
    sessions = response.json()

    # Verify the order
    assert len(sessions) == 3
    assert sessions[0]["human_objective"] == "third"  # Most recent
    assert sessions[1]["human_objective"] == "second"
    assert sessions[2]["human_objective"] == "first"  # Oldest

def test_get_sessions_respects_limit(client: TestClient, test_sessions_dir: Path, monkeypatch):
    """
    Tests that the endpoint returns only the most recent N sessions, respecting
    the MAX_SESSIONS_TO_RETURN limit.
    """
    # Set a small limit for the test
    limit = 5
    monkeypatch.setattr("operator_console.main.MAX_SESSIONS_TO_RETURN", limit)

    # Create more sessions than the limit
    for i in range(limit + 2):
        s = RuntimeSession(human_objective=f"session_{i}")
        (test_sessions_dir / f"{s.session_id}.json").write_text(s.model_dump_json())
        time.sleep(0.01)

    response = client.get("/console/sessions")
    assert response.status_code == 200
    sessions = response.json()

    assert len(sessions) == limit
    # The most recent session should be session_6 (index 6)
    assert sessions[0]["human_objective"] == f"session_{limit + 1}"
