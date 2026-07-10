# Agents Guide: Canon Gate

This document explains the architecture of the Canon Gate framework, how to run it, and the purpose of each key file. It is intended for AI agents working on this repository.

## 1. Core Architecture: Two-Phase Validation with Runtime Discovery

Canon Gate's architecture provides two complementary runtime capabilities:

1.  **Runtime Discovery (`GET /manifest`)**: A read-only mechanism that allows external systems (like LLM agents) to discover the current policy surface, including allowed actions, parameters, and constraints. This is **not** a validation phase.
2.  **Runtime Enforcement (`POST /execute`)**: A "Strong Middle" pipeline that performs deterministic, two-phase validation on a submitted `ActionProposal`.

The two validation phases are:

-   **Phase 1: Ingress Validation (The `Core`)**: The `canon_gate.core` package asks, "Is this *type* of action allowed?" by checking the proposal against `policy.toml`.
-   **Phase 2: Egress Validation (The `Adapter`)**: Before execution, the specific `Adapter` asks, "Are the *parameters* for this action safe?" This is governed by a separate `adapter_policy.toml` and verified by the adapter's own Pydantic parameter schemas.

The `core` and `boundary` packages facilitate this:

-   **`canon_gate.core`**: This is the pure, isolated, and secure validation engine. It has no knowledge of the outside world (e.g., HTTP, file systems).
-   **`canon_gate.boundary`**: This is the interaction layer that connects the `core` to the outside world, sets up adapter configurations, and orchestrates the request flows.

## 2. Key Files & Their Locations

-   **`canon_gate/core/`**:
    -   `models.py`: Defines the data contracts for `ActionProposal`, `GateDecision`, public `Manifest` schemas, and internal `AdapterManifest` schemas.
    -   `policy.py`: The core **Ingress** validation engine.
    -   `config.py`: Loads and parses `policy.toml` and `adapter_policy.toml` without mixing metadata descriptions with validation constraints.
    -   `sanitize.py`: Handles input sanitization logic.
    -   `adapters.py`: Defines the abstract `BaseAdapter` interface requiring a `get_manifest()` method.
    -   `manifest_generator.py`: **The Manifest Builder.** Merges the adapters' intrinsic capabilities with live, runtime-loaded policy constraints to construct the final runtime manifest.
-   **`canon_gate/boundary/`**:
    -   `main.py`: The FastAPI entry point. Registers adapters dynamically on `lifespan` startup, stores the registry in `app.state`, and exposes it to endpoints via Dependency Injection.
    -   `demo_ui_routes.py`: The backend for the interactive web demo. Uses dependency injection to retrieve the adapter registry.
    -   `audit.py`: Structured logging.
    -   `decorator.py`: The `@protected_by_canon_gate` decorator.
    -   `reference_proposal_generator.py`: **Reference simulator.** Converts natural language to an `ActionProposal` for demo/reference purposes.
    -   `adapters/`: Contains concrete adapter implementations.
        -   `script_adapter.py`: Executes predefined, allowlisted Python scripts from the `/scripts` directory. Uses a dedicated `ScriptAdapterParameters` Pydantic model.
        -   `mock_adapter.py`: A mock adapter used for testing that simulates running SQL queries. Uses `MockAdapterParameters` Pydantic model.
-   **`scripts/`**: Contains simple Python scripts executed by the `ScriptAdapter`.
-   **`static/index.html`**: The frontend single-page application for the interactive demo.
-   **`policy.toml`**: The Ingress Policy configuration file (rules only, no documentation).
-   **`adapter_policy.toml`**: The Egress Policy configuration file for adapters.
-   **`pyproject.toml`**: Project metadata and dependencies.
-   **`tests/`**: The `pytest` test suite, fully utilizing `pytest` fixtures for clean application and dependency mock-ups.

## 3. Runtime Discovery & Manifest Flow

To avoid mixing documentation/metadata with governance logic in configuration files, Canon Gate uses an adapter-driven manifest flow:

1.  **Adapters as Capability Sources**: Each adapter exposes a single `get_manifest() -> AdapterManifest` method. It defines the actions it supports, its human-readable description, and its required parameter structure by deriving details from its own inner **Pydantic parameter model** (e.g., `ScriptAdapterParameters`).
2.  **Policies as Governance Sources**: TOML configuration files (`policy.toml` and `adapter_policy.toml`) define the rules (global list of allowed actions, allowed script scripts, forbidden SQL keywords).
3.  **Manifest Builder (`generate_manifest`)**: The builder requests the capabilities from each adapter and layers on the policy constraints from configuration files, producing the final public `Manifest` returned by `GET /manifest`.

## 4. State Management & Dependency Injection

Do **NOT** use global mutable registries to register or access adapters. Canon Gate manages adapter state strictly through FastAPI's dependency injection system:

-   **Registration**: Adapters are registered dynamically on startup inside `main.py`'s `lifespan` context, then stored on `app.state.adapter_registry`.
-   **Access**: Endpoints obtain the active registry using the `get_adapter_registry` dependency:
    ```python
    @app.post("/execute")
    def execute_endpoint(
        proposal: ActionProposal,
        adapter_registry: Annotated[Dict, Depends(get_adapter_registry)]
    ):
        return run_execute_flow(proposal, adapter_registry)
    ```

In test suites (`tests/`), use a `pytest` fixture with the `TestClient` context manager. This ensures the app's `lifespan` handler runs and populates the registry correctly for every test run.

## 5. LLM Integration Guide

When prompting an LLM to use Canon Gate, feed it the output of `GET /manifest`. Instruct the LLM to choose the appropriate action and respond with a JSON object that strictly adheres to the generic `ActionProposal` schema and the parameter schemas detailed in the manifest.

---
*You must return only a single, valid JSON object matching the ActionProposal schema. Your response must contain ONLY the JSON block, with no conversational preamble or markdown packaging:*
```json
{
  "action": "string",
  "reason": "string",
  "parameters": {
    "key1": "value1",
    "key2": 123
  }
}
```
---

## 6. How to Run

### Installation
Install the package in "editable" mode with its development dependencies.

```bash
pip install -e .[dev]
```

### Running the Service
Use `uvicorn` to run the web service.

```bash
# Run in standard mode
uvicorn canon_gate.boundary.main:app

# Run in development mode (to activate demo routes)
CANON_GATE_ENV="development" uvicorn canon_gate.boundary.main:app --reload
```

## 7. Testing
The test suite utilizes standard `pytest` fixtures. To run the tests:

```bash
pytest
```
