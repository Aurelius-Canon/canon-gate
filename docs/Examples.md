# Examples: Experiencing Canon Gate

This document demonstrates the primary ways Canon Gate can be explored, evaluated, and integrated. It assumes you are familiar with the `CoreConcepts.md` glossary and focuses on architectural behavior rather than implementation.

For details on policy configuration, see `docs/Configuration.md`.

---
## Example 1 — The Runtime Protocol (Recommended)
This is the **flagship demonstration** of the repository. It demonstrates the complete, end-to-end `Runtime Protocol` in action, illustrating how an external **Runtime Host** discovers policy, orchestrates an LLM, and submits an `ActionProposal` for governance.

This experience demonstrates:
-   `Runtime Discovery` (`GET /manifest`)
-   `Runtime Enforcement` (`POST /execute`)
-   Client-side termination for `Unsatisfiable` objectives
-   `Runtime Host` orchestration
-   Observation via the `Operator Console`
-   `GateDecision` generation for `Allowed`, `Egress Denied`, and client-aborted scenarios

The recommended way to experience this is by following the "Golden Path" walkthrough in the main `README.md`. This is the canonical first experience for any new user.

---
## Example 2 — Direct HTTP API Interaction
For service-to-service integrations, testing, or building custom runtimes, you can interact directly with Canon Gate's HTTP API. These examples demonstrate the core architectural outcomes of the `Runtime Enforcement` pipeline.

### ✅ Allowed Request (Ingress + Egress Pass)
This example demonstrates a perfect "happy path." The `ActionProposal` is allowed by the global Ingress policy (`policy.toml`) and then successfully passes the fine-grained parameter validation at the adapter's Egress gate (`adapter_policy.toml`).

```bash
curl -X POST http://127.0.0.1:8000/execute -H "Content-Type: application/json" -d '{
  "action": "execute_script",
  "reason": "Write the demonstration artifact.",
  "parameters": { "script_name": "write_demonstration_artifact" }
}'
```

### ❌ Denied at Ingress
This example demonstrates a global policy block. The `ActionProposal` is immediately rejected because its action type (`send_email`) is not in the `allowed` list in `policy.toml`. The request never reaches the adapter.

```bash
curl -X POST http://127.0.0.1:8000/execute -H "Content-Type: application/json" -d '{
  "action": "send_email",
  "reason": "Send invoice to customer.",
  "parameters": { "to": "user@example.com" }
}'
```

### ❌ Denied at Egress (Parameter-Level)
This is the most powerful demonstration of the new architecture. The action `execute_script` and the `script_name` are both allowed, but the `script_args` are not. The core runtime's Egress validation deterministically blocks the proposal before it ever reaches the adapter because `--delete` is not in the `allowed_args` list for this script in `adapter_policy.toml`.

```bash
curl -X POST http://127.0.0.1:8000/execute -H "Content-Type: application/json" -d '{
  "action": "execute_script",
  "reason": "Attempting to bypass policy with a disallowed argument.",
  "parameters": { 
    "script_name": "write_demonstration_artifact",
    "script_args": ["--delete"]
  }
}'
```

### ❌ Denied at Egress (Resource-Level)
This example demonstrates a simpler adapter-level policy block. The action type (`execute_script`) is permitted by the global Ingress policy, but the adapter's policy does not contain an entry for the requested resource. The Egress validation determines that `"delete_demonstration_artifact"` is not in its list of configured scripts from `adapter_policy.toml`. Execution is prevented.

```bash
curl -X POST http://127.0.0.1:8000/execute -H "Content-Type: application/json" -d '{
  "action": "execute_script",
  "reason": "Attempting to run a script not defined in the policy.",
  "parameters": { "script_name": "delete_demonstration_artifact" }
}'
```

---
## Example 3 — Execution Failure
This example demonstrates a critical architectural distinction: an action that is **allowed by policy** but **fails during execution**. This is fundamentally different from a policy denial.

Here, the policy permits the action, but the script itself exits with an error. Canon Gate correctly captures this failure state in the final `GateDecision`.

```bash
curl -X POST http://127.0.0.1:8000/execute -H "Content-Type: application/json" -d '{
  "action": "execute_script",
  "reason": "Testing the system's failure reporting.",
  "parameters": { "script_name": "fail" }
}'
```

The resulting `GateDecision` shows `allowed: true`, but the `execution` block clearly reports `"status": "failed"`, along with the captured `stderr` and non-zero `exit_code`.

```json
{
  "allowed": true,
  "checks": { ... },
  "execution": {
    "status": "failed",
    "message": "ERROR: This script is designed to fail.",
    "output": {
      "stdout": "",
      "stderr": "ERROR: This script is designed to fail.",
      "exit_code": 1
    }
  },
  ...
}
```
