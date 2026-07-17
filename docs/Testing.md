# Testing Guide

This document explains the purpose, organization, and philosophy of the Canon Gate test suite. Its goal is to help contributors validate their changes in a way that preserves the project's architectural integrity.

## 1. Testing Philosophy
The test suite is the primary mechanism for guaranteeing the correctness and stability of Canon Gate. It exists to verify:
-   **Deterministic Policy Evaluation**: That the Ingress and Egress gates apply policy rules consistently and predictably.
-   **Runtime Protocol Correctness**: That the interaction between the Runtime Host and Canon Gate adheres to the defined protocol.
-   **Architectural Boundaries**: That the ownership boundaries between orchestration (Host), governance (Gate), and execution (Adapters) are strictly maintained.
-   **Adapter Behavior**: That adapters correctly perform Egress validation and execute their downstream logic.
-   **Regression Prevention**: That new changes do not break existing functionality or weaken architectural invariants.

Contributors should view the test suite not as an obstacle to pass, but as a tool for validating that their changes are architecturally sound.

## 2. Running the Test Suite

First, ensure that the development dependencies are installed in your virtual environment:
```bash
pip install -e .[dev]
```

Next, activate the project's virtual environment:

**Windows (PowerShell)**
```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

Then execute the complete test suite:
```bash
python -m pytest
```

Running the suite from within the project's virtual environment ensures that the repository's pinned dependencies are used rather than packages installed globally on the system. It also ensures that the repository's root directory is added to Python's search path, preventing module import errors.


## 3. Test Organization
The `tests/` directory is organized by architectural component, with each file having a clear responsibility:

-   `test_main.py`: Validates the primary API routes (`/execute`) and the overall request/response flow for both allowed and denied actions.
-   `test_runtime_host.py`: A comprehensive suite for the reference **Runtime Host**. It validates the full end-to-end orchestration logic by mocking external boundaries (APIs, CLI) and asserting the integrity of the final `RuntimeSession` object. This includes verifying the session metadata, the correctness of the generated `timeline` for both allowed and denied scenarios, and the precise interpretation of `GateDecision`.
-   `test_manifest.py`: Validates that the **Runtime Discovery** endpoint (`GET /manifest`) correctly generates the machine-readable `Runtime Contract`.
-   `test_operator_console.py`: Validates the backend API for the **Operator Console**. Ensuring that `RuntimeSession` objects are correctly written, retrieved by ID, and listed in the correct most-recent-first order.
-   `test_cli.py`: Validates the Command-Line Interface (CLI), including the `canon-gate init` bootstrap behaviors, template generation, and safety/overwrite protection.
-   `test_script_adapter.py`: Provides targeted validation for the **ScriptAdapter**, testing its specific Egress policy logic and error handling.
-   `test_decorator.py`: Validates the lightweight, in-process `@protected_by_canon_gate` integration pattern.
-   `test_validation.py`: Unit tests the core policy evaluation logic in isolation.
-   `test_scripts.py`: Unit tests the individual helper scripts that adapters may call.

## 4. Architectural Coverage
The tests are designed to validate behavior across the entire **Runtime Enforcement** pipeline:

```text
Runtime Discovery (`test_manifest.py`)
        │
        ▼
Runtime Enforcement (`test_main.py`)
        │
        ▼
Ingress (`test_validation.py`)
        │
        ▼
Egress (`test_script_adapter.py`)
        │
        ▼
Adapter Execution (`test_script_adapter.py`)
        │
        ▼
GateDecision (validated in multiple tests)
```
This structure ensures that testing is organized around architectural behavior rather than isolated implementation details wherever possible.

## 5. Contributor Expectations
-   **New Features Require Tests**: Any new feature, enhancement, or bug fix should be accompanied by tests that validate its correctness.
-   **Preserve Existing Tests**: Tests should not be weakened or removed to make a change pass. If a test must be changed, the reasoning should be clearly justified.
-   **Protect Invariants**: All changes must preserve the architectural invariants (e.g., Two-Phase Validation, ownership boundaries) protected by the test suite.

## 6. Regression Philosophy
For a "Strong Middle" governance tool like Canon Gate, preventing regressions in behavior is critical. The test suite is the primary safeguard for the project's core promises. It protects:
-   **The Runtime Protocol contract**, ensuring that updates do not break compliant client implementations.
-   **Deterministic policy enforcement**, ensuring that rules are always applied consistently.
-   **The `GateDecision` schema**, ensuring that the immutable audit receipt remains a reliable source of truth.
-   **Ownership boundaries**, preventing concerns like orchestration and execution from leaking into the governance core.
