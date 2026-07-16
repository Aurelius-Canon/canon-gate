# Configuration

Canon Gate's policy enforcement is driven by two simple, human-readable configuration files. This document explains what they are, where they live, and how they participate in the policy enforcement pipeline.

### 1. What is Configurable?
Canon Gate's core behavior is configured through its policy files:
-   **Ingress Policy**: The global rules that determine which high-level actions are permitted *at all*.
-   **Egress Policy**: The adapter-specific rules that govern the *parameters* of an action before it is executed.
-   **Default-Deny Behavior**: The security-first principle that the system follows when configuration is missing.

### 2. Configuration Location & Ownership
Canon Gate intentionally separates global authorization from adapter-specific authorization. This is reflected in its two configuration files:

-   `policy.toml` → **Global Ingress Policy**
    -   This file is owned by the Canon Gate operator. It defines the top-level "allow list" of action types permitted across the entire system.

-   `adapter_policy.toml` → **Adapter-Specific Egress Policy**
    -   This file is owned by the adapter authors and operators. It defines fine-grained rules for each individual adapter (e.g., which scripts the `ScriptAdapter` can run, or which keywords the `QueryAdapter` must block).

### 3. How Configuration is Evaluated
The policy files are evaluated sequentially as part of the "Two-Phase Validation" enforcement flow:

```text
ActionProposal
      │
      ▼
`policy.toml` (Global Ingress Check)
      │
      ▼
`adapter_policy.toml` (Adapter Egress Check)
      │
      ▼
  Execution
```
An incoming `ActionProposal` is first checked against the global rules in `policy.toml`. If it passes, it is then routed to the appropriate adapter, which uses the rules in `adapter_policy.toml` to perform its final checks before execution.

### 4. Behavior When Configuration is Missing
**Canon Gate is designed to fail closed.** Missing configuration never results in broader execution permissions. If the `policy.toml` file cannot be loaded, Canon Gate enters a "default-deny" mode and will reject all actions, logging a warning:
```
⚠️ policy.toml not found — default-deny mode enabled
```
This ensures that a misconfigured deployment remains secure by default.

### 5. A Minimal Example
-   **`policy.toml`** allows the `execute_script` action globally:
    ```toml
    [actions]
    allowed = ["execute_script"]
    ```
-   **`adapter_policy.toml`** provides a specific allow list for just that adapter:
    ```toml
    [execute_script_adapter]
    allowed_scripts = [
        "write_demonstration_artifact",
        "health_check"
    ]
    ```
In this scenario, proposing `execute_script` with the parameter `health_check` would be allowed, but proposing it with `shutdown_server` would be blocked by the adapter at the Egress stage.

### 6. Architectural Separation
The separation between `policy.toml` and `adapter_policy.toml` is a deliberate architectural choice. It allows global, high-level governance to be managed independently from the specific, fine-grained execution rules that belong to individual adapters. This strengthens ownership boundaries and improves the overall modularity and security of the system.
