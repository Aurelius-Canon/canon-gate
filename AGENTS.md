# Agents Guide: Canon Gate Operational Contract

This document is the operational contract for AI agents working in this repository. It defines the architectural invariants, development rules, and core commands you must use.

It is not a replacement for the full documentation. For detailed explanations, follow the links to the `/docs` directory.

---

## 1. Core Mandates & Invariants

You **MUST** adhere to these architectural principles at all times.

- **Two-Phase Validation is Non-Negotiable**: The system is built on a two-phase validation model (Ingress and Egress). Do not attempt to bypass or merge these phases.
  - *See [docs/Architecture.md](./docs/Architecture.md) for details.*

- **Separation of Concerns is Critical**: The repository is divided into three distinct responsibilities. Do not mix them.
  - **`canon_gate/` (Governance)**: Owns policy enforcement.
  - **`runtime_host/` (Orchestration)**: Owns the client-side protocol and reasoning engine interaction.
  - **`operator_console/` (Observation)**: Owns the operational UI and the persistence layer for session data.

-   **The Runtime Protocol is Immutable**: The interaction flow between the Runtime Host and Canon Gate is fixed. Do not alter the protocol steps.
  - *See [docs/RuntimeProtocol.md](./docs/RuntimeProtocol.md) for the full protocol.*

-   **Upstream Clients Must Fail Fast (The `UNSATISFIABLE` Invariant)**: When building or modifying a Runtime Host (or any upstream client), the client **MUST** be designed to fail fast. If a human objective cannot be semantically satisfied by any capability in the discovered manifest, the client must explicitly identify the objective as `UNSATISFIABLE` and terminate execution gracefully **before** sending a proposal to Canon Gate. It must never fabricate or substitute a different action.

-   **Adapters Own Execution**: Canon Gate owns policy, but adapters own the actual execution of tasks. Never place execution logic inside the Canon Gate core.
  - *See [docs/Adapters.md](./docs/Adapters.md) for how to build adapters.*

---

## 2. Repository Philosophy & Decision Framework

### Repository Philosophy
When multiple designs are technically valid, always prefer the one that:
-   **Strengthens ownership boundaries** between governance, orchestration, and observation.
-   **Minimizes coupling** between components and external libraries.
-   **Removes duplicate sources of truth** (e.g., config vs. code).
-   **Improves composability and explainability** of the governance pipeline.
-   **Preserves deterministic behavior** over probabilistic reasoning.

### Architectural Decision Checklist
Before implementing any feature or change, mentally apply this checklist:
1.  **Ownership:** Which component (Host, Gate, Console, or Adapter) owns this responsibility?
2.  **Boundaries:** Does this change preserve the strict boundaries between these components?
3.  **Source of Truth:** Does this introduce a new or duplicate source of truth?
4.  **Coupling:** Does this change increase coupling between systems?
5.  **Abstraction:** Can this extend an existing abstraction (e.g., an existing adapter) instead of creating a new one?
6.  **Determinism:** Does this preserve the deterministic behavior of policy enforcement?

---

## 3. Development Rules & Conventions

### Core Conventions
-   **State Management**: Do **NOT** use global mutable registries. State, such as the adapter registry, is managed exclusively through FastAPI's `lifespan` context and dependency injection (`Depends`).
  - *See [docs/IntegrationGuide.md](./docs/IntegrationGuide.md) for implementation details.*

-   **Configuration**: Policy is defined in `.toml` files (`policy.toml`, `adapter_policy.toml`). Do not hard-code policy rules in Python code.
  - *See [docs/Configuration.md](./docs/Configuration.md) for details.*

-   **Sensitive Data**: Never log the content of an `ActionProposal`. Use the `decision_id` for tracing and debugging.

### Dependency Policy
-   **Standard Library First:** Prefer the Python standard library whenever practical.
-   **Architectural Value:** New third-party dependencies must only be introduced if they provide clear, substantial architectural value. Avoid dependency bloat.
-   **Before Adding a Dependency, Explain:**
    1. Why the Python standard library is insufficient.
    2. Why the dependency belongs inside Canon Gate rather than the Runtime Host or Operator Console.
    3. The long-term maintenance implications of the dependency.

### Code Style
-   **Consistency:** Preserve existing naming conventions, type hints, and docstrings.
-   **Layering:** Maintain strict architectural separation of concerns (e.g., keep the `core/` package pure and free of HTTP or file-system dependencies).
-   **Validation:** Run the project's formatting, linting, and test commands before considering work complete.

---

## 4. Repository Map: Key Files

This is a high-level map of the most important packages and files.

-   **`canon_gate/`**: The core policy enforcement service.
    -   `core/`: The pure, isolated, and secure validation engine.
        -   `models.py`: Defines `ActionProposal`, `GateDecision`, and `Manifest`.
        -   `policy.py`: The core **Ingress** validation engine.
        -   `adapters.py`: Defines the `BaseAdapter` interface.
    -   `boundary/`: The interaction layer (API, adapters).
        -   `main.py`: The FastAPI entry point.
        -   `adapters/`: Concrete adapter implementations.
-   **`runtime_host/`**: The external client that orchestrates the Runtime Protocol.
-   **`operator_console/`**: The operational UI.
-   **`docs/`**: The canonical source for all detailed documentation.
-   **`policy.toml`**: The Ingress policy file.
-   **`adapter_policy.toml`**: The Egress policy file.

---

## 5. Core Commands

### Installation
Install the package in "editable" mode with its development dependencies.

```bash
pip install -e .[dev]
```

### Running the Service
The service can be run using the new CLI command or `uvicorn` directly.

**Standard (Packaged Experience):**
```bash
canon-gate serve
```

**Development (with Hot-Reload):**
The `uvicorn` command is recommended for development as it provides live reloading on code changes.
```bash
# Run in development mode (recommended for dev)
CANON_GATE_ENV="development" uvicorn canon_gate.boundary.main:app --reload
```

### Testing
Run the test suite using `pytest`.

```bash
pytest
```
