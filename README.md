# Canon Gate

Canon Gate is a reference implementation of a policy-enforced execution layer.

It is designed to sit between systems that generate actions and the systems that execute them.

Whether the source is an LLM, an autonomous agent, an automation workflow, or a human operator, Canon Gate provides a structured decision point before execution.

This repository provides:
- a working control flow
- policy enforcement primitives
- a pluggable adapter model
- a demo illustrating allowed and blocked actions

It does not provide a full agent runtime or production-hardened policies.

---

# 🧠 What Canon Gate Does

Canon Gate introduces a structured flow where every action is validated before execution:

```
Input → Proposal → Ingress Validation → Decision → Adapter → Egress Validation → Execution
```

## 1. Decision Engine (Core Responsibility)

Canon Gate processes an `ActionProposal` and produces a `GateDecision`.

This is the **mandatory checkpoint** before any action is executed.

## 2. Execution via Adapters

Once an action is approved (`allowed: true`), execution is handled by an **Adapter**.

Adapters are pluggable components that connect Canon Gate to real systems.

Examples:

* `DatabaseAdapter` → executes queries
* `EmailAdapter` → sends messages
* `IacAdapter` → applies infrastructure changes

Canon Gate governs **whether** something can happen.
Adapters define **how** it happens.

---

# 🧩 Core Concepts

### ActionProposal

A structured representation of an intended action.

Examples:

* run database query
* modify infrastructure
* send email to users
* invoke system function
* access sensitive data

---

### Validation

A set of policy checks applied to a proposal.

Includes:

* input sanitization
* rule-based validation
* environment-specific policy logic

---

### Decision

A structured result indicating:

* whether the action is allowed
* why it passed or failed
* which checks were applied

---

### Boundary Layer

The interaction layer of Canon Gate.

Includes:

* API endpoints (`/validate_output`, `/execute`)
* decorators for Python integration
* request/response handling
* integration points with applications

---

### Adapters (Execution Layer)

Adapters are pluggable execution components that connect approved decisions to real systems.

Canon Gate provides:

* structure
* decision logic
* validation

You provide:

* execution logic
* credentials
* system-specific safeguards

---

# 🚀 Quickstart: See Canon Gate in Action

The fastest way to understand Canon Gate is to run the interactive demo.

## Step 1 — Install Dependencies

```bash
pip install -e .[dev]
```

## Step 2 — Run in Development Mode

<details>
<summary>▶️ Run command for your OS</summary>

**macOS / Linux**

```bash
CANON_GATE_ENV="development" uvicorn canon_gate.boundary.main:app --reload
```

**Windows (PowerShell)**

```powershell
$env:CANON_GATE_ENV="development"; uvicorn canon_gate.boundary.main:app --reload
```

</details>

## Step 3 — Open the Demo

Navigate to:

```
http://127.0.0.1:8000/demo_ui
```

---

## 🧪 Try these examples

* **"run health check"** → should be allowed
* **"start backup"** → should be allowed
* **"shutdown the system"** → should be blocked by Egress policy
* **"send an email"** → should be blocked by Ingress policy

Observe how Canon Gate:

* allows safe actions
* blocks unsafe or unauthorized ones
* explains *why*
* emits a clear execution trace

---

# 🔌 Extending Canon Gate: Writing a Custom Adapter

Canon Gate is designed to be easily extended with your own tools. To connect Canon Gate to a real-world external system, you simply write a custom **Adapter** that inherits from `BaseAdapter`.

For example, let's create a custom billing adapter that integrates with a payment gateway (like Stripe) to safely govern automated customer refunds.

### 1. Write Your Custom Adapter

Create a new file in `canon_gate/boundary/adapters/my_billing_adapter.py`:

```python
from canon_gate.core.adapters import BaseAdapter
from canon_gate.core.models import ActionProposal, ActionRejected

class MyBillingAdapter(BaseAdapter):
    """
    Safely governs customer refunds before communicating with your billing API.
    """
    action_name = "refund_customer"

    def execute(self, proposal: ActionProposal) -> dict:
        amount = proposal.parameters.get("amount")
        customer_id = proposal.parameters.get("customer_id")

        if not amount or not customer_id:
            raise ActionRejected("Egress Blocked: Missing required parameters 'amount' or 'customer_id'.")

        # 1. Egress Policy Check (Parameters)
        if amount > 1000:
            raise ActionRejected(
                f"Egress Blocked: Refund of ${amount} exceeds automated safety limit ($1000)."
            )

        # 2. Execution (Real-World Integration with Stripe SDK)
        # stripe.Refund.create(charge=...)
        return {
            "status": "succeeded",
            "message": f"Successfully refunded ${amount} to customer {customer_id}."
        }
```

### 2. Register the Adapter

Open `canon_gate/boundary/main.py` and register your adapter inside the `register_adapters()` function:

```python
from .adapters.my_billing_adapter import MyBillingAdapter

def register_adapters():
    # ... (existing adapters)

    billing_adapter = MyBillingAdapter()
    ADAPTER_REGISTRY[billing_adapter.action_name] = billing_adapter
```

### 3. Send the Gated Request

Your application can now submit a structured JSON `ActionProposal` payload to the `/execute` endpoint to safely run this transaction under policy enforcement:

```bash
curl -X POST http://127.0.0.1:8000/execute \
     -H "Content-Type: application/json" \
     -d '{
       "action": "refund_customer",
       "reason": "Customer was double-charged on invoice 9918",
       "parameters": {
         "customer_id": "cust_123",
         "amount": 50.00
       }
     }'
```

---

# 🎯 What the Demo Demonstrates

The interactive demo shows the full Canon Gate decision flow:

1. A user provides an instruction
2. The system generates a structured `ActionProposal`
3. Canon Gate evaluates the proposal against policy
4. The action is either **allowed** or **blocked**
5. The system displays:

   * the proposed action
   * the decision result
   * the reasoning and trace
   * the execution outcome (or prevented execution)

This demonstrates how Canon Gate acts as a **control layer between intent and execution**.

---

# 🤝 Integrating Canon Gate

There are two primary ways to integrate Canon Gate into an application or workflow.

### 1. Via HTTP API

Run Canon Gate as a standalone service and interact with it through HTTP endpoints such as `/execute`.

This approach is useful for:
- multi-service architectures
- non-Python applications
- centralized validation flows
- audit-oriented orchestration systems

*See the "Advanced Usage: API and Policy Testing" section for examples.*

---

### 2. As a Python Decorator

For Python applications, Canon Gate provides the `@protected_by_canon_gate` decorator for lightweight in-process policy enforcement.

This approach allows policy validation to be applied directly to Python execution flows before a protected function executes.

*See the "Python Decorator Integration" section for details.*

---

# ⚙️ Advanced Usage: API and Policy Testing

Canon Gate can be used directly via API.

## 1. Configure Policies

### `policy.toml` (Ingress Policy)

Defines which action types are allowed:

```toml
[actions]
allowed = ["run_query", "generate_report", "execute_script"]
```

---

### `adapter_policy.toml` (Egress Policy)

Defines adapter-specific constraints:

```toml
[run_query_adapter]
forbidden_keywords = ["delete", "drop", "insert", "update"]

[execute_script_adapter]
allowed_scripts = ["health_check", "backup"]
```

---

## 2. Send Test Requests

<details>
<summary>▶️ View API examples (allowed / blocked)</summary>

### ✅ Allowed (passes ingress + egress)

This example uses the new `ScriptAdapter` to run a predefined, allowed script.

```bash
curl -X POST http://127.0.0.1:8000/execute -H "Content-Type: application/json" -d '{
  "action": "execute_script",
  "reason": "Run the system health check.",
  "parameters": { "script_name": "health_check" }
}'
```

This example shows the `MockRunQueryAdapter` allowing a safe, read-only query.

```bash
curl -X POST http://127.0.0.1:8000/execute -H "Content-Type: application/json" -d '{
  "action": "run_query",
  "reason": "Fetch user data",
  "parameters": { "sql": "SELECT * FROM users;" }
}'
```

---

### ❌ Blocked at Ingress

```bash
curl -X POST http://127.0.0.1:8000/execute -H "Content-Type: application/json" -d '{
  "action": "delete_database",
  "reason": "Not allowed by policy",
  "parameters": {}
}'
```

---

### ❌ Blocked at Egress

```bash
curl -X POST http://127.0.0.1:8000/execute -H "Content-Type: application/json" -d '{
  "action": "run_query",
  "reason": "Malicious attempt",
  "parameters": { "sql": "SELECT *; DELETE FROM users;" }
}'
```

</details>

---

### 🧠 Two-Phase Validation

Canon Gate enforces **defense in depth**:

* **Ingress** → Is this type of action allowed?
* **Egress** → Are the specific parameters safe?

---

# 🐍 Python Decorator Integration

Canon Gate also provides a lightweight decorator for local Python integration.

The `@protected_by_canon_gate` decorator can be used to wrap sensitive Python functions with Canon Gate policy checks before the function executes.

```python
@protected_by_canon_gate(action_type="run_special_report")
def run_special_report(user_id: str):
    return {"status": "report generated"}
```

When the wrapped function is called, Canon Gate:

* builds an `ActionProposal`
* validates it against policy
* allows the function to run if approved
* blocks execution and returns a `GateDecision` if denied

This is useful when you want policy enforcement directly inside Python application logic without calling the HTTP API.

The decorator is intended as a lightweight integration path. For richer structured request handling and audit logging, use the `/execute` API flow.

---

# ⚙️ Configuration

Policies are loaded from `policy.toml` (Ingress) and `adapter_policy.toml` (Egress). See the "Adapters (Execution Layer)" section under "Core Concepts" for more details on adapter-specific configurations.

If `policy.toml` is missing:

```
⚠️ policy.toml not found — default-deny mode enabled
```

---

# ⚠️ Security Notice

<details>
<summary>⚠️ Read before production use</summary>

Canon Gate is an early-stage open-source framework.

Current validation and sanitization are **illustrative**, not production-grade.

### Limitations

* simple pattern-based sanitization
* minimal example policies
* no adversarial hardening

---

### Canon Gate provides:

* structured decision flow
* validation hooks
* policy enforcement framework

---

### Canon Gate does NOT provide:

* full prompt injection protection
* guaranteed safe execution
* production-ready policies

---

### Production usage requires:

* environment-specific policy design
* robust validation logic
* threat modeling
* secure execution adapters

</details>

---

# 🧭 Project Scope

Canon Gate is:

* a framework for governing actions
* a reference architecture for controlled execution
* a foundation for decision-aware systems

It is **not** a turnkey security product.

---

## Non-Goals

Canon Gate is not:

- an autonomous agent framework
- a replacement for application security review
- a guarantee of safe execution
- a complete compliance solution
- a substitute for environment-specific threat modeling

Canon Gate is intended to provide structured validation,
policy enforcement, and execution governance primitives.

---

# 📦 Dependency Management

Dependencies are defined in `pyproject.toml`.

This is the canonical source of truth.

---

# 🧪 Testing

Run:

```bash
pytest
```

The test suite covers:

* validation logic
* execution flow
* decorator integration
* route registration

---

# 🧠 Philosophy

Canon Gate separates:

* **Decision** → *Should this happen?*
* **Execution** → *How does this happen?*

This enables systems to:

* reason before acting
* enforce policy boundaries
* provide auditability and trace

---

# 🧱 Architecture

```
canon_gate/
  core/        → validation and decision logic
  boundary/    → APIs, decorators, integrations
```

This is a **Strong Middle architecture**:

* core remains pure and isolated
* boundary handles interaction

---

# 📌 Status

Canon Gate is under active development.

This release is intended as:

* a reference implementation
* a framework for experimentation
* a foundation for extension

---

# 🤝 Contributing

Contributions are welcome.

Focus areas:

* clarity
* correctness
* architectural consistency

---

# 🧾 License

Licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE).

