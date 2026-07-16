# Integration Guide

This document explains how to integrate Canon Gate into your own applications and systems. It assumes you are already familiar with the vocabulary in `CoreConcepts.md`.

> **Note:** The Canon Gate CLI is a convenience interface for running the reference implementation. It is not required for integrating Canon Gate into your own applications. Production integrations typically communicate directly with the Canon Gate HTTP API using the Runtime Protocol.

## Integration Philosophy

Canon Gate is not a replacement for your application; it is a deterministic governance layer that sits in the "Strong Middle" between your application's intent and its execution.

A successful integration preserves the following ownership boundaries:

-   **Your Application Owns:**
    -   Proposal Generation & Orchestration
    -   Business Logic & Downstream Systems
    -   Credentials & Execution

-   **Canon Gate Owns:**
    -   Runtime Discovery & Runtime Enforcement
    -   Policy Evaluation & Execution Authorization
    -   `GateDecision` Generation

**Adapters** are the components that bridge this gap, allowing Canon Gate to authorize an action while your application's code handles the actual execution.

## Integration Options

There are three primary patterns for integrating with Canon Gate.

### 1. The Runtime Protocol (Recommended)

This is the primary, flagship integration model demonstrated by the repository. It is designed for agentic systems, workflow engines, and any application that needs to dynamically discover and adapt to policy at runtime.

The flow is orchestrated by a **Runtime Host**, which is part of your application, not Canon Gate.

```text
Human Objective
      │
      ▼
Your Runtime Host
      │
      ▼
GET /manifest (Runtime Discovery)
      │
      ▼
ActionProposal
      │
      ▼
POST /execute (Runtime Enforcement)
      │
      ▼
GateDecision
      │
      ▼
Your Application
```
In this pattern, your Runtime Host dynamically adapts to the `Runtime Contract` published by Canon Gate's `/manifest` endpoint. The reference `runtime_host.py` is one example of such a host; you are free to implement your own to fit your application's specific needs.

### 2. Direct HTTP API

You can interact with Canon Gate directly as a standard service-to-service integration. This involves calling its two core API endpoints:
-   `GET /manifest`: To perform Runtime Discovery.
-   `POST /execute`: To submit an `ActionProposal` for Runtime Enforcement.

This approach is best for:
-   Multi-service or microservice architectures.
-   Non-Python applications.
-   Centralized governance services that interact directly with Canon Gate over HTTP.

*See `docs/Examples.md` for `curl` examples of this pattern.*

### 3. Python Decorator

For lightweight, in-process use cases within a Python application, Canon Gate provides the `@protected_by_canon_gate` decorator. This allows you to apply policy enforcement directly to a Python function.

```python
@protected_by_canon_gate(action_type="run_special_report")
def run_special_report(user_id: str):
    return {"status": "report generated"}
```
This is the simplest integration path but is best suited for scenarios where the full orchestration capabilities of the Runtime Protocol are not required.

## Choosing an Integration Pattern

| Integration      | Best For                                                              |
| ---------------- | --------------------------------------------------------------------- |
| Runtime Protocol | **Runtime orchestration, agentic systems, and dynamic workflows.**    |
| HTTP API         | Service-to-service integrations and non-Python environments.          |
| Python Decorator | Lightweight, in-process policy enforcement in Python applications.    |

---
### Note for Contributors
Internal implementation details, such as how Canon Gate manages adapter state, are documented in the `docs/Contributing.md` guide.
