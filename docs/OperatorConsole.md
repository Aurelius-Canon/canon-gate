# Operator Console: Observing the Runtime Protocol

Navigate to the Operator Console to see a live-updating view of Runtime Protocol sessions:
```
http://127.0.0.1:8000/console
```

## The Role of the Console

The Operator Console is the reference **observability interface** for the Runtime Protocol. While the Runtime Host and Canon Gate execute the protocol steps, the console provides a human-friendly interface to watch these interactions as they happen.

Its purpose is to make the abstract flow of the Runtime Protocol concrete and inspectable.

## What it Shows

The console presents a list of **Runtime Protocol Sessions**. Each session represents a single, complete execution of the protocol, starting from a human's objective (or other upstream request) and ending with a final `GateDecision` returned by Canon Gate.

For each session, the console allows you to inspect:

-   **Session Summary**: A high-level overview, including the initial human objective, the final status, which adapter was used, and whether the action was ultimately allowed or denied.
-   **Final Action Proposal**: The exact, structured `ActionProposal` that the reasoning engine (LLM) generated and the Runtime Host submitted to Canon Gate.
-   **Final Gate Decision**: The complete, immutable `GateDecision` object returned by Canon Gate, which contains the full audit trail of Ingress/Egress checks and the execution result.

By providing a detailed record of each step, the console is an essential tool for debugging policy, understanding Runtime Protocol execution, and auditing governed actions.
