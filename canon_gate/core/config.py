from __future__ import annotations

import toml
from pydantic import BaseModel, Field
from typing import List, Set
import logging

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

# Load Ingress Policy (policy.toml)
_policy_config = PolicyConfig()
try:
    with open("policy.toml", "r") as f:
        policy_data = toml.load(f)
    _policy_config = PolicyConfig.model_validate(policy_data)
except FileNotFoundError:
    logging.warning(
        "policy.toml not found. Canon Gate is operating in default-deny mode for ingress. "
        "No actions will be allowed until a policy.toml file is provided."
    )
except Exception as e:
    logging.error(f"Failed to load or parse policy.toml: {e}")
    # Fallback to default-deny
    _policy_config = PolicyConfig()

# Load Egress Policy (adapter_policy.toml)
_adapter_policy_config = AdapterPolicyConfig()
try:
    with open("adapter_policy.toml", "r") as f:
        adapter_policy_data = toml.load(f)
    _adapter_policy_config = AdapterPolicyConfig.model_validate(adapter_policy_data)
except FileNotFoundError:
    # This is not a critical error, it just means adapters won't have egress policies.
    pass
except Exception as e:
    logging.error(f"Failed to load or parse adapter_policy.toml: {e}")
    # Fallback to default (likely empty) policies
    _adapter_policy_config = AdapterPolicyConfig()


# --- Publicly Exposed Settings ---

# Ingress Settings
ALLOWED_ACTIONS: Set[str] = _policy_config.actions.allowed

# Egress Settings
RUN_QUERY_FORBIDDEN_KEYWORDS: Set[str] = _adapter_policy_config.run_query_adapter.forbidden_keywords
SCRIPT_ADAPTER_ALLOWED_SCRIPTS: Set[str] = _adapter_policy_config.execute_script_adapter.allowed_scripts
