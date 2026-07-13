# Configuration

Canon Gate evaluates policy using two configuration files:

- `policy.toml` — Defines Ingress policy (which action types are globally permitted).
- `adapter_policy.toml` — Defines Egress policy (which parameters or execution behaviors are permitted for each adapter).

Together these files define the runtime policy enforced by Canon Gate.

If `policy.toml` is missing, Canon Gate defaults to **deny** rather than allowing execution.

```
⚠️ policy.toml not found — default-deny mode enabled
```
