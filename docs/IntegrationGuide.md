# Integration Guide

In a real integration, Canon Gate does not replace your application.

Instead, your application continues to own:

- proposal generation
- business logic
- downstream systems
- credentials
- execution

Canon Gate provides:

- policy evaluation
- execution authorization
- structured audit generation

Adapters connect these two responsibilities.

Once Canon Gate approves an ActionProposal, it invokes your adapter.

Your adapter performs the real-world action using your application's existing systems and returns the execution result back to Canon Gate.

Canon Gate then assembles the final GateDecision and returns it to the calling application.

---

There are two primary ways to integrate Canon Gate into an application or workflow.

## 1. Via HTTP API

Run Canon Gate as a standalone service and interact with it through HTTP endpoints such as `/execute`.

This approach is useful for:
- multi-service architectures
- non-Python applications
- centralized validation flows
- audit-oriented orchestration systems

*See the [Examples](./Examples.md) for more details.*

---

## 2. As a Python Decorator

For Python applications, Canon Gate provides the `@protected_by_canon_gate` decorator for lightweight in-process policy enforcement.

This approach allows policy validation to be applied directly to Python execution flows before a protected function executes.

```python
@protected_by_canon_gate(action_type="run_special_report")
def run_special_report(user_id: str):
    return {"status": "report generated"}
```

When the wrapped function is called, Canon Gate:

* builds an `ActionProposal`
* validates it against policy
* allows the function to run if approved
* returns a `GateDecision` describing the outcome

This is useful when you want policy enforcement directly inside Python application logic without calling the HTTP API.

The decorator is intended as a lightweight integration path. For richer structured request handling and audit logging, use the `/execute` API flow.

---

## State Management & Dependency Injection

Do **NOT** use global mutable registries to register or access adapters. Canon Gate manages adapter state strictly through FastAPI's dependency injection system:

-   **Registration**: Adapters are registered dynamically on startup inside `main.py`'s `lifespan` context, then stored on `app.state.adapter_registry`.
-   **Access**: Endpoints obtain the active registry using the `get_adapter_registry` dependency:
    ```python
    @app.post("/execute")
    def execute_endpoint(
        proposal: ActionProposal,
        adapter_registry: Annotated[Dict, Depends(get_adapter_registry)]
    ):
        return run_execute_flow(proposal, adapter_registry)
    ```

In test suites (`tests/`), use a `pytest` fixture with the `TestClient` context manager. This ensures the app's `lifespan` handler runs and populates the registry correctly for every test run.
