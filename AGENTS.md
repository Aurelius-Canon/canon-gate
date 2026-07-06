# Agents Guide: Canon Gate

This document explains the architecture of the Canon Gate framework, how to run it, and the purpose of each key file. It is intended for AI agents working on this repository.

## 1. Core Architecture: Two-Phase "Strong Middle"

Canon Gate's architecture uses a "Strong Middle" design that performs two distinct validation phases. This is the most important concept for an agent to understand.

-   **Phase 1: Ingress Validation (The `Core`)**: The `canon_gate.core` package asks, "Is this *type* of action allowed?" by checking against `policy.toml`.
-   **Phase 2: Egress Validation (The `Adapter`)**: Before execution, the specific `Adapter` asks, "Are the *parameters* for this action safe?" This is governed by a separate `adapter_policy.toml`.

The `core` and `boundary` packages facilitate this:

-   **`canon_gate.core`**: This is the pure, isolated, and secure validation engine. It has no knowledge of the outside world (e.g., HTTP, file systems).
-   **`canon_gate.boundary`**: This is the interaction layer that connects the `core` to the outside world and orchestrates the two-phase flow.

## 2. Key Files & Their Locations

-   **`canon_gate/core/`**:
    -   `models.py`: Defines the `ActionProposal` and `GateDecision` data contracts.
    -   `policy.py`: The core **Ingress** validation engine.
    -   `config.py`: Loads and parses `policy.toml` and `adapter_policy.toml`.
    -   `sanitize.py`: Handles input sanitization logic.
    -   `adapters.py`: Defines the abstract `BaseAdapter` interface.
-   **`canon_gate/boundary/`**:
    -   `main.py`: The FastAPI entry point, which orchestrates the two-phase flow.
    -   `audit.py`: Structured logging.
    -   `decorator.py`: The `@protected_by_canon_gate` decorator.
    -   `demo_ui_routes.py`: The backend for the interactive web demo.
    -   `reference_proposal_generator.py`: **Reference simulator.** Converts natural language to an `ActionProposal` for demo/reference purposes.
    -   `adapters/`: Contains concrete adapter implementations.
        -   `script_adapter.py`: **The canonical demo adapter.** Executes predefined, allowlisted Python scripts from the `/scripts` directory.
        -   `mock_adapter.py`: A mock adapter used for testing that simulates running SQL queries.
-   **`scripts/`**:
    -   Contains the simple Python scripts (`health_check.py`, `backup.py`, etc.) that are executed by the `ScriptAdapter`.
-   **`static/index.html`**: The frontend single-page application for the interactive demo.
-   **`policy.toml`**: The Ingress Policy configuration file.
-   **`adapter_policy.toml`**: The Egress Policy configuration file for adapters.
-   **`pyproject.toml`**: Project metadata and dependencies.
-   **`tests/`**: The `pytest` test suite.

## 3. LLM Integration Guide

When prompting an LLM to use Canon Gate, instruct it to generate a JSON object matching the generic `ActionProposal` schema defined in `canon_gate.core.models`.

---
*You must return only a single, valid JSON object. Do not include markdown formatting. Your JSON must match this exact schema:*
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

## 4. How to Run

### Installation
First, install the package in "editable" mode with its development dependencies.

```bash
pip install -e .[dev]
```

### Running the Service
Use `uvicorn` to run the web service. **Note that the application object (`app`) is now located in `canon_gate.boundary.main`**.

```bash
# Run in standard mode
uvicorn canon_gate.boundary.main:app

# Run in development mode (to activate demo routes)
CANON_GATE_ENV="development" uvicorn canon_gate.boundary.main:app --reload
```

## 5. Testing
The test suite is aligned with the `core`/`boundary` architecture and provides full coverage for the validation logic, `/execute` endpoint, mock adapter, and decorator. Run it from the project root.

```bash
pytest
```
