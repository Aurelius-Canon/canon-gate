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
-   **Phase 2: Egress Validation (The `Core`, guided by `Adapter` Policy)**: Before execution, the `canon_gate.core` runtime asks, "Are the *parameters* for this action safe?" This is governed by `adapter_policy.toml`.

The `core` and `boundary` packages facilitate this:

-   **`canon_gate.core`**: This is the pure, isolated, and secure validation engine. It has no knowledge of the outside world (e.g., HTTP, file systems).
-   **`canon_gate.boundary`**: This is the interaction layer that connects the `core` to the outside world, sets up adapter configurations, and orchestrates the request flows.

## 🛡️ Upstream Responsibility: The UNSATISFIABLE Pattern (Fail-Fast)

To keep Canon Gate lightweight, stateless, and completely proposal-centric, the framework intentionally delegates the mapping of "Human Objectives" to the upstream client (the Runtime Host). Canon Gate is designed to answer the question, "Is this specific `ActionProposal` permitted?" It is *not* designed to answer, "Does this proposal satisfy the user's intent?"

Therefore, maintaining alignment between human intent and execution is a critical, non-negotiable responsibility of the **Runtime Host**:

1.  **Semantic Mapping**: The client's reasoning engine (e.g., an LLM) must map the user's high-level objective to the documented capabilities in the discovered `/manifest`.
2.  **Deterministic Failure**: If no capability in the manifest semantically satisfies the objective, the client's reasoning engine **must NOT** creatively fabricate an `ActionProposal` or substitute an unrelated action (which would lead to "semantic drift").
3.  **Graceful Termination**: Instead, the reasoning engine must explicitly return an `UNSATISFIABLE` outcome, and the Runtime Host must terminate execution gracefully **before** submitting anything to Canon Gate.

By enforcing this boundary, we ensure that:
-   **Reasoning failures fail fast** on the client-side.
-   **Canon Gate remains highly secure** and unpolluted by semantic reasoning, planning, or ontology logic.

