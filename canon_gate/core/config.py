from __future__ import annotations

import toml
from pydantic import BaseModel, Field
from typing import List, Set
import logging
from importlib import resources

# --- Ingress Policy Models ---

class ActionsConfig(BaseModel):
    allowed: Set[str] = Field(default_factory=set)

class PolicyConfig(BaseModel):
    actions: ActionsConfig = ActionsConfig()

# --- Egress Policy Models ---

class RunQueryAdapterPolicy(BaseModel):
    forbidden_keywords: Set[str] = Field(default_factory=set)

class ScriptAdapterPolicy(BaseModel):
    allowed_scripts: Set[str] = Field(default_factory=set)

class AdapterPolicyConfig(BaseModel):
    run_query_adapter: RunQueryAdapterPolicy = RunQueryAdapterPolicy()
    execute_script_adapter: ScriptAdapterPolicy = ScriptAdapterPolicy()

# --- Settings Loading ---

def _load_policy_from_package_or_local(filename: str) -> dict:
    """
    Tries to load a policy file first from the package resources,
    and falls back to the local directory for development.
    """
    try:
        # For installed packages, resources are in the 'canon_gate' top-level package
        # We assume policy files are installed alongside the package.
        # importlib.resources.files returns a Traversable object.
        # .parent gives us its container, and we joinpath to the sibling file.
        policy_path = resources.files('canon_gate').parent.joinpath(filename)
        if policy_path.is_file():
            return toml.loads(policy_path.read_text())
    except (ModuleNotFoundError, FileNotFoundError):
        pass  # Fallback to local file

    # Fallback for local development, where the file is in the root
    try:
        with open(filename, "r") as f:
            return toml.load(f)
    except FileNotFoundError:
        return {} # Return empty dict if not found in either location

# Load Ingress Policy (policy.toml)
_policy_config = PolicyConfig()
try:
    policy_data = _load_policy_from_package_or_local("policy.toml")
    if policy_data:
        _policy_config = PolicyConfig.model_validate(policy_data)
    else:
        logging.warning(
            "policy.toml not found. Canon Gate is operating in default-deny mode for ingress. "
            "No actions will be allowed until a policy.toml file is provided."
        )
except Exception as e:
    logging.error(f"Failed to load or parse policy.toml: {e}")
    _policy_config = PolicyConfig()

# Load Egress Policy (adapter_policy.toml)
_adapter_policy_config = AdapterPolicyConfig()
try:
    adapter_policy_data = _load_policy_from_package_or_local("adapter_policy.toml")
    if adapter_policy_data:
        _adapter_policy_config = AdapterPolicyConfig.model_validate(adapter_policy_data)
except Exception as e:
    logging.error(f"Failed to load or parse adapter_policy.toml: {e}")
    _adapter_policy_config = AdapterPolicyConfig()

# --- Publicly Exposed Settings ---

# Ingress Settings
ALLOWED_ACTIONS: Set[str] = _policy_config.actions.allowed

# Egress Settings
RUN_QUERY_FORBIDDEN_KEYWORDS: Set[str] = _adapter_policy_config.run_query_adapter.forbidden_keywords
SCRIPT_ADAPTER_ALLOWED_SCRIPTS: Set[str] = _adapter_policy_config.execute_script_adapter.allowed_scripts
