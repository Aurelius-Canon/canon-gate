import pytest
from fastapi.testclient import TestClient

from canon_gate.boundary.main import create_app


@pytest.fixture(scope="module")
def client() -> TestClient:
    """
    A pytest fixture that sets up a TestClient for the application.
    The TestClient context manager handles the app's lifespan events.
    """
    app = create_app(env="testing")
    with TestClient(app) as test_client:
        yield test_client


def test_get_manifest_adapter_driven(client: TestClient):
    """
    Tests the GET /manifest endpoint to ensure it returns a valid and
    accurate policy manifest derived from the new adapter-driven architecture.
    """
    response = client.get("/manifest")
    assert response.status_code == 200

    manifest = response.json()

    # --- Basic Structure Validation ---
    assert manifest["name"] == "Canon Gate Policy Manifest"
    assert "actions" in manifest
    assert isinstance(manifest["actions"], list)
    # generate_report is in policy.toml but no adapter supports it, so it shouldn't be here.
    assert len(manifest["actions"]) == 2

    # --- Content Validation (more specific) ---
    actions_map = {action["action"]: action for action in manifest["actions"]}

    # --- Validate 'execute_script' action ---
    assert "execute_script" in actions_map
    execute_script_action = actions_map["execute_script"]

    assert (
        execute_script_action["description"] == "Executes a predefined system script."
    )
    assert execute_script_action["adapter"] == "execute_script_adapter"
    assert len(execute_script_action["parameters"]) == 2

    # Validate 'script_name' parameter
    script_name_param = execute_script_action["parameters"][0]
    assert script_name_param["name"] == "script_name"
    assert "without the .py extension" in script_name_param["description"]
    assert script_name_param["allowed_values"] == ["fail", "health_check", "write_demonstration_artifact"]

    # Validate constraints
    assert len(execute_script_action["constraints"]) == 1
    assert "allowed scripts: ['fail', 'health_check', 'write_demonstration_artifact']" in execute_script_action["constraints"][0]

    # --- Validate 'run_query' action ---
    assert "run_query" in actions_map
    run_query_action = actions_map["run_query"]

    assert "mock database" in run_query_action["description"]
    assert run_query_action["adapter"] == "run_query_adapter"
    assert len(run_query_action["parameters"]) == 1
    assert run_query_action["parameters"][0]["name"] == "query"

    # Validate constraints
    assert "must not contain forbidden keywords" in run_query_action["constraints"][0]
    assert "DROP" in run_query_action["constraints"][0].upper() # Check for keyword
