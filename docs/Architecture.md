# Architecture

Canon Gate's architecture is designed to provide a deterministic policy layer between probabilistic decision-making and real-world execution while allowing applications to retain ownership of their own systems.

## 🧠 Architectural Responsibilities

Canon Gate intentionally separates three architectural responsibilities:

**Proposal Generation**
> What does the application intend to do?

Owned by the upstream runtime or integrating application.

---

**Policy Evaluation**
> Should this action be permitted?

Owned by Canon Gate.

Ingress evaluates whether the action type is permitted.

Egress evaluates whether the requested execution parameters are permitted.

---

**Execution**
> Perform the approved action.

Owned by the integrating application's adapters.

Adapters execute using the application's existing systems, credentials, and business logic.

## Design Principles

Canon Gate deterministically governs structured intent and delegates approved actions to adapter-owned execution. Downstream systems remain responsible for their own execution semantics and behavior.

* **Canon Gate owns policy evaluation.**
* **Adapters own downstream execution.**
* **External systems own execution semantics and side effects.**

## Strong Middle Architecture

```text
canon_gate/
├── core/
│   ├── Policy evaluation
│   ├── Manifest Generation
│   ├── Models
│   └── GateDecision generation
│
└── boundary/
    ├── API routes
    ├── Adapters
    ├── Decorators
    └── Reference proposal generation
```

Canon Gate follows a **Strong Middle** architecture.

The core owns deterministic policy evaluation.

The boundary layer owns integration with external systems.

Proposal generation remains upstream.

Execution remains downstream.

Canon Gate sits in between as the deterministic policy authority.

## Two-Phase Validation with Runtime Discovery

Canon Gate's architecture provides two complementary runtime capabilities:

1.  **Runtime Discovery (`GET /manifest`)**: A read-only mechanism that allows external systems (like LLM agents) to discover the current policy surface, including allowed actions, parameters, and constraints. This is **not** a validation phase.
2.  **Runtime Enforcement (`POST /execute`)**: A "Strong Middle" pipeline that performs deterministic, two-phase validation on a submitted `ActionProposal`.

The two validation phases are:

-   **Phase 1: Ingress Validation (The `Core`)**: The `canon_gate.core` package asks, "Is this *type* of action allowed?" by checking the proposal against `policy.toml`.
-   **Phase 2: Egress Validation (The `Adapter`)**: Before execution, the specific `Adapter` asks, "Are the *parameters* for this action safe?" This is governed by a separate `adapter_policy.toml` and verified by the adapter's own Pydantic parameter schemas.

The `core` and `boundary` packages facilitate this:

-   **`canon_gate.core`**: This is the pure, isolated, and secure validation engine. It has no knowledge of the outside world (e.g., HTTP, file systems).
-   **`canon_gate.boundary`**: This is the interaction layer that connects the `core` to the outside world, sets up adapter configurations, and orchestrates the request flows.
