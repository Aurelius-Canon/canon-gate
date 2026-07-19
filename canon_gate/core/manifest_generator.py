from typing import Any, Dict

from canon_gate.core.adapters import BaseAdapter
from canon_gate.core.config import (
    ALLOWED_ACTIONS,
    RUN_QUERY_FORBIDDEN_KEYWORDS,
    SCRIPT_ADAPTER_POLICIES,
)
from canon_gate.core.models import Manifest, ManifestAction, ManifestParameter


def generate_manifest(adapter_registry: Dict[str, BaseAdapter]) -> Manifest:
    """
    Dynamically generates the runtime policy manifest by combining the declared
    capabilities of registered adapters with the currently loaded policy constraints.

    Args:
        adapter_registry: The current adapter registry.

    Returns:
        The fully constructed Manifest object.
    """
    manifest = Manifest()

    # Iterate through adapters as the source of truth for capabilities
    for adapter_name, adapter in adapter_registry.items():
        adapter_manifest = adapter.get_manifest()

        for adapter_action in adapter_manifest.actions:
            action_name = adapter_action.name

            # GOVERNANCE STEP: Only include actions that are globally allowed by policy
            if action_name not in ALLOWED_ACTIONS:
                continue

            # Create the final ManifestAction for the public manifest
            manifest_action = ManifestAction(
                action=action_name,
                description=adapter_action.description,
                adapter=adapter_manifest.adapter_name,
            )

            # Copy parameters from the adapter's declared schema
            for param in adapter_action.parameters:
                manifest_action.parameters.append(ManifestParameter(**param.model_dump()))

            # POLICY ENRICHMENT: Layer on the runtime constraints from config
            if action_name == "execute_script":
                allowed_script_names = sorted([p.name for p in SCRIPT_ADAPTER_POLICIES])
                for param in manifest_action.parameters:
                    if param.name == "script_name":
                        param.allowed_values = allowed_script_names
                manifest_action.constraints.append(
                    f"The 'script_name' parameter must be one of the following allowed scripts: {allowed_script_names}"
                )

            if action_name == "run_query":
                manifest_action.constraints.append(
                    f"The 'query' parameter must not contain forbidden keywords: {sorted(list(RUN_QUERY_FORBIDDEN_KEYWORDS))}"
                )
            
            manifest.actions.append(manifest_action)
    
    # Sort actions for a deterministic output
    manifest.actions.sort(key=lambda x: x.action)

    return manifest
