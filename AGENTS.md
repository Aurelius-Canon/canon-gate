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

## 5. The Runtime Host and Protocol

To demonstrate Canon Gate governing a live LLM agent in production without coupling the gateway to any specific AI framework, the repository introduces the concept of an external **Runtime Host** (implemented as `runtime_host.py`).

The Runtime Host acts as a completely independent client. It coordinates the execution lifecycle by acting as an orchestrator, translating natural language objectives into structured actions through a strict protocol.

### 5.1 Division of Responsibilities

-   **The Runtime Host Owns**:
    -   **Runtime Discovery**: Querying the `/manifest` endpoint to fetch the policy surface.
    -   **Host Context Construction**: Composing the system instructions, tools, and objective into a structured text context.
    -   **Reasoning Invocation**: Communicating with the external reasoning engine (such as the Gemini CLI).
    -   **ActionProposal Validation**: Structurally validating that the LLM's raw output matches the `ActionProposal` schema.
    -   **Submission & Presentation**: Submitting the proposal to the `/execute` endpoint and rendering the final `GateDecision` to the user.

-   **Canon Gate Owns**:
    -   **Runtime Enforcement**: Two-phase, deterministic validation (Ingress and Egress) of incoming `ActionProposal` payloads.
    -   **Execution Authorization**: Determining if a proposed action is allowed.
    -   **Adapter Execution**: Running the approved action via a registered adapter.
    -   **GateDecision Generation**: Assembling the final, immutable audit receipt.

### 5.2 The Runtime Protocol in Action

The complete end-to-end protocol is demonstrated by the `runtime_host.py` reference implementation. The host coordinates with Canon Gate to translate a high-level human objective into a governed, auditable action.

```text
Human Objective
       │
       ▼
Runtime Host: GET /manifest (Runtime Discovery)
       │
       ▼
Runtime Host: Host Context Construction (dynamic tools + constraints)
       │
       ▼
Reasoning Engine (Gemini CLI)
       │
       ▼
Runtime Host: ActionProposal Validation (structural check of raw JSON)
       │
       ▼
Runtime Host: POST /execute (Runtime Enforcement Submission)
       │
       ▼
Canon Gate: Ingress Validation (policy.toml)
       │
       ▼
Canon Gate: Egress Validation (adapter_policy.toml)
       │
       ▼
Canon Gate: Adapter Execution (script_adapter / mock_adapter)
       │
       ▼
Canon Gate: GateDecision Generation (immutable receipt)
       │
       ▼
Runtime Host: GateDecision Presentation (stdout rendering)
```

The protocol flow is:
1.  **Human Objective**: A user provides a goal in natural language (e.g., "Create a project summary").
2.  **Runtime Discovery**: The Runtime Host queries the `GET /manifest` endpoint to receive a machine-readable contract of all currently allowed actions and their parameters.
3.  **Host Context Construction**: The host combines the user's objective with the manifest's tool descriptions into a single prompt for the reasoning engine.
4.  **Reasoning**: The reasoning engine (Gemini) processes the context and generates a structured `ActionProposal` in JSON format.
5.  **Proposal Validation**: The Runtime Host performs a basic structural validation on the JSON output from the LLM.
6.  **Enforcement Submission**: The host submits the validated `ActionProposal` to Canon Gate's `POST /execute` endpoint.
7.  **Canon Gate Enforcement**:
    -   **Ingress**: Canon Gate checks if the proposed action (e.g., `execute_script`) is in `policy.toml`.
    -   **Egress**: The designated adapter (e.g., `ScriptAdapter`) checks if the action's parameters (e.g., the `script_name`) are permitted by its own policies in `adapter_policy.toml`.
8.  **Adapter Execution**: If both validation phases pass, the adapter executes the action.
9.  **GateDecision Generation**: Canon Gate assembles the final, immutable `GateDecision`, which includes the original proposal, the validation outcome, and the execution result.
10. **Result Presentation**: The Runtime Host receives the `GateDecision` and presents the final result to the user.

This flow is demonstrated through two scenarios in the reference implementation:

-   **Allowed Scenario**: Objective is `"Create a project summary."`. The `create_project_summary` script is in the egress policy allowlist, so the action is permitted, and a summary file is generated.
-   **Denied Scenario**: Objective is `"Shut down the system."`. The `shutdown` script is **not** in the egress policy allowlist. The action is deterministically denied by the `ScriptAdapter` at the Egress stage, and no execution occurs.

By following this protocol, the Runtime Host adapts itself to Canon Gate's published execution contract. Canon Gate remains completely unaware of LLMs, prompt engineering, or agent reasoning patterns.

### 5.3 Reasoning Engine Prompting Guidelines

When constructing host contexts for a reasoning engine, use the following system instructions as a base. They must instruct the LLM to choose an action from the discovered manifest and return ONLY a valid JSON object matching the `ActionProposal` schema.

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
