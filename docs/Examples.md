# Examples: API and Policy Testing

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

This example uses the `ScriptAdapter` to run an allowed script (`health_check`).

```bash
curl -X POST http://127.0.0.1:8000/execute -H "Content-Type: application/json" -d '{
  "action": "execute_script",
  "reason": "Run the system health check.",
  "parameters": { "script_name": "health_check" }
}'
```

---

### ❌ Blocked at Ingress

This example proposes `"send_email"`, which fails Ingress validation because it is not in the `allowed` list inside `policy.toml`. The adapter is never reached.

```bash
curl -X POST http://127.0.0.1:8000/execute -H "Content-Type: application/json" -d '{
  "action": "send_email",
  "reason": "Send invoice to customer.",
  "parameters": { "to": "user@example.com" }
}'
```

---

### ❌ Blocked at Egress

This example proposes `"execute_script"` with `"script_name": "shutdown"`. This passes Ingress validation but is rejected inside the `ScriptAdapter` during Egress validation because `"shutdown"` is not in the `allowed_scripts` list inside `adapter_policy.toml`. Execution is prevented.

```bash
curl -X POST http://127.0.0.1:8000/execute -H "Content-Type: application/json" -d '{
  "action": "execute_script",
  "reason": "Malicious attempt to stop server.",
  "parameters": { "script_name": "shutdown" }
}'
```

---

### ⚠️ Testing Execution Failures

This example uses the `fail.py` script to demonstrate how Canon Gate reports an execution failure. The action is **allowed** by policy (Ingress and Egress), but the script itself fails. Canon Gate catches this and reports it in the final `GateDecision`.

*(Note: `"fail"` must be in the `allowed_scripts` list in `adapter_policy.toml` for this to pass Egress validation.)*

```bash
curl -X POST http://127.0.0.1:8000/execute -H "Content-Type: application/json" -d '{
  "action": "execute_script",
  "reason": "Testing the system s failure reporting.",
  "parameters": { "script_name": "fail" }
}'
```

The resulting `GateDecision` will indicate that the action was `allowed`, but the execution `status` is `"failed"`. The `stderr` from the script is captured and included in the result.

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

</details>

---

## 3. Secondary Example: Interactive Web UI

The repository includes a simple, interactive web demonstration at the `/demo_ui` endpoint. This UI allows you to submit a free-form text prompt, which is then used to generate and execute an `ActionProposal`.

It is a simplified example of the HTTP API and is useful for quick, interactive testing, but the **Runtime Host is the canonical, flagship demonstration** of Canon Gate's capabilities.

To use it:
1. Run the Canon Gate server.
2. Navigate to `http://127.0.0.1:8000/demo_ui` in your browser.
