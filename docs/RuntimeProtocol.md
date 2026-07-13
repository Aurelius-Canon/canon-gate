# Runtime Protocol

Canon Gate defines a Runtime Protocol that separates runtime orchestration from deterministic policy enforcement.

The reference implementation includes an external **Runtime Host** (implemented as `runtime_host.py`) which demonstrates this protocol by coordinating a reasoning engine, Canon Gate, and downstream execution without coupling Canon Gate to any specific runtime implementation, agent framework, or model provider.

The Runtime Host acts as an independent orchestration component that consumes Canon Gate's Runtime Protocol. It coordinates the execution lifecycle by acting as an orchestrator, translating natural language objectives into structured actions through a strict protocol.

The Runtime Host coordinates with Canon Gate to translate a high-level human objective into a governed, auditable action.

This strict division of labor guarantees that:
-   **The Runtime Host** owns discovery, runtime context construction, and communication with the reasoning engine, proposal submission, and presentation of the resulting GateDecision.
-   **Canon Gate** remains a pure, LLM-independent security gate focused solely on deterministic governance and adapter-owned execution.

## Protocol Invariants

• Runtime Discovery is read-only.

• Runtime Discovery precedes Runtime Enforcement.

• Runtime Enforcement is deterministic.

• Runtime Hosts own orchestration.

• Canon Gate owns policy evaluation.

• Adapters own execution.

• GateDecision is the immutable result of policy evaluation.


## Division of Responsibilities

-   **The Runtime Host Owns**:
    -   **Runtime Contract Discovery**: Querying the `/manifest` endpoint to fetch Canon Gate's machine-readable execution contract.
    -   **Runtime Context Construction**: Composing the system instructions, tools, and objective into a structured context.
    -   **Reasoning Invocation**: Communicating with the external reasoning engine (such as the Gemini CLI).
    -   **ActionProposal Validation**: Structurally validating that the LLM's raw output matches the `ActionProposal` schema.
    -   **Submission & Presentation**: Submitting the proposal to the `/execute` endpoint and rendering the final `GateDecision` to the user.

-   **Canon Gate Owns**:
    -   **Runtime Enforcement**: Two-phase, deterministic validation (Ingress and Egress) of incoming `ActionProposal` payloads.
    -   **Execution Authorization**: Determining if a proposed action is allowed.
    -   **Adapter Execution**: Running the approved action via a registered adapter.
    -   **GateDecision Generation**: Assembling the final, immutable audit receipt.

## The Runtime Protocol in Action

The reference Runtime Host (`runtime_host.py`) demonstrates the Runtime Protocol using the following sequence.

```text
Human Objective
       │
       ▼
Runtime Host: GET /manifest (Runtime Contract Discovery)
       │
       ▼
Runtime Host: Runtime Context Construction (dynamic tools + constraints)
       │
       ▼
Reasoning Engine (reference: Gemini CLI)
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
2.  **Runtime Contract Discovery**: The Runtime Host queries the `GET /manifest` endpoint to receive a machine-readable execution contract of all currently allowed actions and their parameters.
3.  **Runtime Context Construction**: The host combines the user's objective with the manifest's tool descriptions into a single prompt for the reasoning engine.
4.  **Reasoning**: The reasoning engine (Gemini in this demonstration) processes the context and generates a structured `ActionProposal` in JSON format.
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

By following this protocol, a Runtime Host adapts itself to Canon Gate's published execution contract. Canon Gate remains completely unaware of LLMs, prompt engineering, or agent reasoning patterns.
