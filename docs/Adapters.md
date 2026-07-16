# Extending Canon Gate: Writing a Custom Adapter

Canon Gate is designed to be extended with custom **Adapters**. An adapter is a self-contained component that connects Canon Gate to your application's real-world systems.

A modern adapter has three core responsibilities:
1.  **Define a Parameter Schema**: Use a Pydantic model to define the parameters its action accepts.
2.  **Be Self-Describing**: Implement a `get_manifest()` method that exposes its capabilities and parameter schema.
3.  **Perform Policy-Driven Execution**: Use the `execute()` method to first validate incoming parameters against a policy (`adapter_policy.toml`) and then perform the action.

This guide demonstrates how to build a correct, policy-driven adapter by examining the built-in `ScriptAdapter`.

---

### 1. Define the Parameter Schema

First, define a Pydantic `BaseModel` that represents the parameters your action requires. This model is the single source of truth for parameter names, types, and descriptions.

`canon_gate/boundary/adapters/script_adapter.py`:
```python
from pydantic import BaseModel, Field

# 1. Define the parameter schema for the adapter's action
class ScriptAdapterParameters(BaseModel):
    script_name: str = Field(
        ..., description="The name of the script to execute (without the .py extension)."
    )
    script_args: list[str] = Field(
        default=[], description="A list of arguments to pass to the script."
    )
```

### 2. Implement `get_manifest()`

The `get_manifest()` method makes your adapter discoverable. It returns an `AdapterManifest` that describes the action and uses the Pydantic model from Step 1 to define the parameters. This is how the Runtime Manifest generator discovers your adapter's capabilities before constructing the Runtime Manifest returned by `GET /manifest`.

`canon_gate/boundary/adapters/script_adapter.py`:
```python
from canon_gate.core.models import AdapterAction, AdapterManifest

class ScriptAdapter(BaseAdapter):
    """
    An adapter for executing predefined python scripts from the /scripts directory.
    """

    # 2. Implement get_manifest to make the adapter self-describing
    def get_manifest(self) -> AdapterManifest:
        """Returns the manifest describing the adapter's capabilities."""
        return AdapterManifest(
            adapter_name="execute_script_adapter",
            actions=[
                AdapterAction.from_pydantic_model(
                    name="execute_script",
                    description="Executes a predefined system script.",
                    model=ScriptAdapterParameters,
                )
            ],
        )
```

### 🧩 Connection: Runtime Discovery

You might wonder: *Who calls `get_manifest()` and why?*

During application startup, Canon Gate automatically discovers every registered adapter by querying its `get_manifest()` method. The manifest generator combines:
-   **Adapter capabilities** (the parameter schemas and descriptions from your Pydantic models)
-   **Runtime policy** (global constraints defined in `policy.toml` and `adapter_policy.toml`)

into the final **Runtime Manifest** returned by the `GET /manifest` endpoint. This allows independent client runtimes (like the Runtime Host) to discover your adapter's interface and dynamic constraints dynamically before proposing an action.

### 3. Implement Policy-Driven Execution

The `execute()` method contains the core logic. It should **not** contain hardcoded rules. Instead, it validates the incoming `ActionProposal`'s parameters against your Pydantic model and policies loaded from `adapter_policy.toml`.

`canon_gate/boundary/adapters/script_adapter.py`:
```python
from canon_gate.core.config import SCRIPT_ADAPTER_ALLOWED_SCRIPTS

def execute(self, proposal: ActionProposal) -> Dict[str, Any]:
    """
    Executes a script after performing Egress validation.
    """
    try:
        params = ScriptAdapterParameters.model_validate(proposal.parameters)
    except ValidationError as e:
        raise ActionRejected(f"Egress validation failed: Invalid parameters: {e}")

    # Egress Validation: Check parameters against a policy loaded from config.
    # SCRIPT_ADAPTER_ALLOWED_SCRIPTS is loaded from adapter_policy.toml
    if params.script_name not in SCRIPT_ADAPTER_ALLOWED_SCRIPTS:
        raise ActionRejected(
            f"Egress validation failed: Script '{params.script_name}' is not in the list of allowed scripts."
        )
    
    # ... (rest of execution logic) ...
```

### 4. Configure the Egress Policy

The adapter's logic depends on a policy from `adapter_policy.toml`. This file defines the specific, deterministic rules your adapter will enforce during Egress validation.

`adapter_policy.toml`:
```toml
[execute_script_adapter]
# An allowlist of script names that the 'execute_script' adapter is
# permitted to execute. If a script is not in this list, it will be
# denied at the Egress gate.
allowed_scripts = [
    "health_check",
    "fail",
    "write_demonstration_artifact",
]
```

### 5. Register the Adapter for Runtime Discovery

Finally, register your adapter in `canon_gate/boundary/main.py` within the `register_adapters()` function. 

Rather than registering an adapter under a single, static action name, Canon Gate maps each of the actions exposed in your adapter's manifest dynamically. This allows a single adapter class to cleanly handle multiple independent actions:

```python
from .adapters.script_adapter import ScriptAdapter

def register_adapters() -> Dict[str, BaseAdapter]:
    registry = {}
    adapters_to_register = [
        # ... (other adapters)
        ScriptAdapter()
    ]

    for adapter in adapters_to_register:
        manifest = adapter.get_manifest()
        for action in manifest.actions:
            registry[action.name] = adapter
            
    return registry
```

By following this pattern, you create a robust, discoverable, and policy-driven adapter that integrates cleanly into the Canon Gate ecosystem.
