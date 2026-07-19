from __future__ import annotations

import toml
from pydantic import BaseModel, Field
from typing import List, Set
import logging
from importlib import resources
from pathlib import Path

# --- Ingress Policy Models ---

class ActionsConfig(BaseModel):
    allowed: Set[str] = Field(default_factory=set)

class PolicyConfig(BaseModel):
    actions: ActionsConfig = ActionsConfig()

# --- Egress Policy Models ---

class RunQueryAdapterPolicy(BaseModel):
    forbidden_keywords: Set[str] = Field(default_factory=set)

class ScriptPolicy(BaseModel):
    name: str
    allowed_args: Set[str] = Field(default_factory=set)

class ScriptAdapterPolicy(BaseModel):
    scripts: List[ScriptPolicy] = Field(default_factory=list)

class AdapterPolicyConfig(BaseModel):
    run_query_adapter: RunQueryAdapterPolicy = RunQueryAdapterPolicy()
    execute_script_adapter: ScriptAdapterPolicy = ScriptAdapterPolicy()

# --- Settings Loading ---

def _load_local_policy(filename: str) -> dict:
    """
    Loads a policy file from the current working directory.
    Does NOT fall back to package-bundled files to maintain
    strict Default-Deny and preserve explicit operator ownership.
    """
    policy_path = Path.cwd() / filename
    try:
        if policy_path.is_file():
            with open(policy_path, "r", encoding="utf-8") as f:
                return toml.load(f)
    except Exception as e:
        logging.error(f"Error reading local policy file '{filename}': {e}")
    return {}

# Load Ingress Policy (policy.toml)
_policy_config = PolicyConfig()
try:
    if not (Path.cwd() / "policy.toml").is_file():
        warning_msg = (
            "\n"
            "===============================================================================\n"
            " No local policy.toml was found.\n\n"
            " Canon Gate is operating in Default-Deny mode.\n"
            " No actions will be permitted until a project policy is supplied.\n\n"
            " To create starter policy files run:\n"
            "     canon-gate init\n"
            "==============================================================================="
        )
        print(warning_msg)
        logging.warning("No local policy.toml was found. Canon Gate is operating in Default-Deny mode.")
    else:
        policy_data = _load_local_policy("policy.toml")
        if policy_data:
            _policy_config = PolicyConfig.model_validate(policy_data)
except Exception as e:
    logging.error(f"Failed to load or parse policy.toml: {e}")
    _policy_config = PolicyConfig()

# Load Egress Policy (adapter_policy.toml)
_adapter_policy_config = AdapterPolicyConfig()
try:
    if (Path.cwd() / "adapter_policy.toml").is_file():
        adapter_policy_data = _load_local_policy("adapter_policy.toml")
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
SCRIPT_ADAPTER_POLICIES: List[ScriptPolicy] = _adapter_policy_config.execute_script_adapter.scripts
