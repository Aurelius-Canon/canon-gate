"""
This package contains adapter implementations that are part of the boundary layer.

Adapters are responsible for:
1.  **Egress Validation:** Applying strict, deterministic checks to the parameters
    of a proposed action before execution.
2.  **Execution:** Interacting with external systems (e.g., databases, APIs,
    shell commands) to carry out the approved action.
"""
from .mock_adapter import MockRunQueryAdapter
from .script_adapter import ScriptAdapter

__all__ = ["MockRunQueryAdapter", "ScriptAdapter"]
