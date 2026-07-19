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

### 3. Initializing Configuration
When installing Canon Gate as a framework (e.g., from PyPI), no local configuration exists in the operator's project. To maintain a strict default-deny posture, Canon Gate operates in default-deny mode by default.

To initialize starter configuration templates in your current working directory, run:
```bash
canon-gate init
```

This creates `policy.toml` and `adapter_policy.toml` pre-populated with demonstration settings suitable for running the reference examples. These files contain a warning header indicating they are templates and should be reviewed and modified before use in production.

### 4. How Configuration is Evaluated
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

### 5. Behavior When Configuration is Missing
**Canon Gate is designed to fail closed.** Missing configuration never results in broader execution permissions. If the `policy.toml` file cannot be loaded, Canon Gate enters a "default-deny" mode and will reject all actions, logging an explicit operator message:
```text
No local policy.toml was found.

Canon Gate is operating in Default-Deny mode.

No actions will be permitted until a project policy is supplied.

To create starter policy files run:

    canon-gate init
```
This ensures that a misconfigured deployment remains secure by default.

### 6. A Minimal Example
-   **`policy.toml`** allows the `execute_script` action globally:
    ```toml
    [actions]
    allowed = ["execute_script"]
    ```
-   **`adapter_policy.toml`** provides a specific, parameter-aware policy for that adapter:
    ```toml
    [execute_script_adapter]
    # A list of policies for each allowed script.
    # If a script is not in this list, it is denied by default.
    scripts = [
      # This script can be called with --verbose, or with no arguments.
      { name = "health_check", allowed_args = ["--verbose"] },
      
      # This script can ONLY be called with no arguments.
      { name = "write_demonstration_artifact", allowed_args = [] },
    ]
    ```
In this scenario, proposing `execute_script` with `script_name: "write_demonstration_artifact"` and `script_args: ["--delete"]` would be deterministically blocked by the core runtime at the Egress stage.

### 6. Architectural Separation
The separation between `policy.toml` and `adapter_policy.toml` is a deliberate architectural choice. It allows global, high-level governance to be managed independently from the specific, fine-grained execution rules that belong to individual adapters. This strengthens ownership boundaries and improves the overall modularity and security of the system.
