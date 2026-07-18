# Operator Console: Observing the Runtime Protocol

Navigate to the Operator Console to see a live-updating view of Runtime Protocol sessions:
```
http://127.0.0.1:8000/console
```

## The Role of the Console

The Operator Console is the reference **observability interface** for the Runtime Protocol. While the Runtime Host and Canon Gate execute the protocol steps, the console provides a human-friendly interface to watch these interactions as they happen.

Its purpose is to make the abstract flow of the Runtime Protocol concrete, inspectable, and persistent.

## The Runtime Session

The console presents a list of **Runtime Sessions**. Each session is a first-class architectural object that represents a single, complete execution of the protocol, from a human's objective to a final `GateDecision`.

The Runtime Host generates this session object, and the reference Operator Console provides the interface for storing and viewing it. The console's backend uses a lightweight, file-based persistence layer, saving each session as a JSON file in the `/sessions` directory.

## What it Shows

For each session, the console allows you to inspect three key areas:

### 1. Session Summary
A high-level grid displaying the most important metadata for the session, including:
- **Overall Status**: `Allowed`, `Denied`, or `Failed`.
- **Human Objective**: The initial request that started the session.
- **Runtime Identifier**: The name and version of the client runtime (e.g., `ReferenceRuntimeHost/0.5.3`).
- **Actor Identifier**: An optional identifier for the specific agent or user operating within the runtime.
- **Timestamps & Duration**: The start time, end time, and total duration of the session.
- **Key Hashes**: The unique `Session ID` and the SHA-256 `Manifest Hash`, which provides a fingerprint of the policy contract at the time of execution.

### 2. Protocol Timeline
This is the core of the observability interface. It is a detailed, step-by-step table that visualizes the entire lifecycle of the Runtime Protocol. Each row represents a `TimelineEvent` and shows:
- **Stage**: The specific step in the protocol (e.g., `Runtime Discovery`, `Canon Gate: Ingress Validation`).
- **Status**: The outcome of the stage, using precise terminology like `Completed`, `Passed`, `Failed`, or `Skipped`. The status is color-coded for quick visual parsing.
- **Timestamp**: When the event occurred.
- **Details**: A collapsible section containing raw JSON for context-specific data, such as validation errors or API endpoints.

### 3. Raw Data
For deep debugging and auditing, the console provides expandable sections to view the raw JSON of the two most important data contracts:
- **Final Action Proposal**: The exact, structured `ActionProposal` that the Runtime Host submitted to Canon Gate.
- **Final Gate Decision**: The complete, immutable `GateDecision` object returned by Canon Gate, which contains the full audit trail of validation checks.

By providing a detailed, persistent record of each step, the console is an essential tool for debugging policy, understanding Runtime Protocol execution, and auditing governed actions.
