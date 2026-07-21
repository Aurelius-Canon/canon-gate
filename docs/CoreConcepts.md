# Core Concepts

This document is the canonical glossary for the Canon Gate ecosystem. It defines the architectural vocabulary used throughout the repository. Its purpose is to define *what things are*, while other documents explain how they interact.

---
### The Actors
The primary components interacting within the system.

#### Runtime Host
-   **What is it?** An external, independent client application that orchestrates a workflow. In this repository, `runtime_host.py` is a reference implementation that coordinates with a reasoning engine (LLM) to achieve a human's objective.
-   **Who owns it?** The integrating application or service. It is not part of Canon Gate.
-   **Why does it exist?** To separate the responsibilities of orchestration (the "how" and "when") from the responsibilities of governance (the "if").

#### Canon Gate
-   **What is it?** A deterministic policy enforcement authority. It is a "Strong Middle" service that sits between a Runtime Host and its execution environment to provide governance.
-   **Who owns it?** Canon Gate owns policy evaluation.
-   **Why does it exist?** To ensure that all actions proposed by a runtime are validated against a clear, deterministic policy before they are performed.

---
### The Interaction & Architecture
The patterns and protocols that define how the actors communicate.

#### Runtime Protocol
-   **What is it?** A formal protocol that governs how a Runtime Host and Canon Gate interact. It includes two main phases: Runtime Discovery and Runtime Enforcement.
-   **Who owns it?** The protocol is a contract defined by Canon Gate. The Runtime Host is a client of this protocol.
-   **Why does it exist?** To provide a standardized, predictable way for an external system to discover and adhere to policy.

#### Strong Middle
-   **What is it?** The core architectural pattern of Canon Gate. It is a dedicated governance layer that sits between proposal generation (e.g., an LLM) and execution (e.g., a database adapter).
-   **Who owns it?** This is an architectural principle of the Canon Gate framework itself.
-   **Why does it exist?** To decouple the probabilistic, complex world of agentic reasoning from the deterministic, secure world of execution.

---
### The Capabilities
The two core runtime functions provided by the Canon Gate service.

#### Runtime Discovery
-   **What is it?** The read-only `GET /manifest` capability. It allows a client to discover the policy surface, including all allowed actions, their parameters, and their constraints.
-   **Who owns it?** This is a service provided by Canon Gate.
-   **Why does it exist?** To allow a Runtime Host to dynamically learn the rules of engagement *before* proposing an action.

#### Runtime Enforcement
-   **What is it?** The `POST /execute` capability. It is a pipeline that performs deterministic, Two-Phase Validation (Ingress and Egress) on a submitted `ActionProposal`.
-   **Who owns it?** This is a service provided by Canon Gate.
-   **Why does it exist?** To serve as the mandatory checkpoint where policy is applied and a final, auditable `GateDecision` is made.

---
### The Data Contracts
The key data structures that flow through the system.

#### Manifest
-   **What is it?** A machine-readable document describing the policy surface. It is the result of combining adapter capabilities with runtime policy configuration.
-   **Who owns it?** It is generated and owned by Canon Gate.
-   **Why does it exist?** To serve as the "Runtime Contract" that a Runtime Host discovers and uses to construct valid proposals.

#### ActionProposal
-   **What is it?** A structured object representing a single, intended action that a Runtime Host wants to perform.
-   **Who owns it?** The Runtime Host. Canon Gate evaluates proposals but never creates them.
-   **Why does it exist?** To provide a standardized, machine-readable format for representing intent so that it can be deterministically evaluated against policy.

#### GateDecision
-   **What is it?** The immutable audit receipt produced by Canon Gate for every `ActionProposal` it evaluates.
-   **Who owns it?** Canon Gate.
-   **Why does it exist?** To provide a definitive, auditable record of whether an action was allowed or denied, why, and what the result of its execution was.

#### UNSATISFIABLE
-   **What is it?** A structured response from a reasoning engine indicating that a user's objective cannot be met with the available tools. This is a critical concept for preventing "semantic drift," where an LLM might otherwise invent an incorrect action.
-   **Who owns it?** The reasoning engine generates it; the Runtime Host must correctly interpret it.
-   **Why does it exist?** To provide an explicit "escape hatch" that allows a Runtime Host to fail gracefully without sending an invalid or semantically incorrect proposal to Canon Gate.

#### RuntimeSession
-   **What is it?** A first-class architectural object that records the complete, end-to-end lifecycle of a single Runtime Protocol execution. It contains metadata like the `runtime_identifier`, `human_objective`, and a detailed `timeline` of events.
-   **Who owns it?** The Runtime Host. The reference Operator Console receives, persists, and visualizes these sessions. Canon Gate has no awareness of them.
-   **Why does it exist?** To provide a canonical, structured record for observing and auditing the entire orchestration flow, not just the final enforcement decision.

---
### The Validation Stages
The two distinct phases of Runtime Enforcement.

#### Ingress
-   **What is it?** The first phase of validation, which checks if the *type* of action in a proposal is globally permitted according to `policy.toml`.
-   **Who owns it?** The Canon Gate core.
-   **Why does it exist?** To provide a high-level, system-wide gate for action types, regardless of their specific parameters.

#### Egress
-   **What is it?** The second phase of validation, performed by the Canon Gate core runtime *before* an action is handed to an adapter. It checks if the specific *parameters* of an action are safe to execute according to the adapter-specific policy in `adapter_policy.toml`.
-   **Who owns it?** The Canon Gate core runtime.
-   **Why does it exist?** To allow for fine-grained, context-specific validation immediately before execution occurs.

---
### Extension & Observation
The components for adding functionality and observing the system.

#### Adapters
-   **What is it?** A pluggable component that connects Canon Gate to a real-world system (e.g., a database, an API). It is a pure execution unit that runs *after* a proposal has been fully validated (both Ingress and Egress) by the core runtime.
-   **Who owns it?** The integrating application developer.
-   **Why does it exist?** To bridge the gap between Canon Gate's policy decisions and the application's concrete execution logic, keeping the two cleanly separated.

#### Operator Console
-   **What is it?** The reference web UI for observing the Runtime Protocol in action.
-   **Who owns it?** It is a reference observation component of the Canon Gate repository.
-   **Why does it exist?** To provide a live, human-friendly view of Runtime Protocol sessions, making the abstract interactions between the Host and the Gate visible and easy to debug.
