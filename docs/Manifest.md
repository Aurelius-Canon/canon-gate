# The Manifest (Runtime Contract)

The `GET /manifest` endpoint provides a read-only capability that introduces Runtime Discovery. It publishes Canon Gate's machine-readable Runtime Contract, allowing external systems (including agents) to discover the current policy surface, including allowed actions, parameters, and constraints, before proposing an action. This is a critical part of the Runtime Protocol, as it allows any Runtime Host to dynamically adapt to Canon Gate's published execution contract before proposing an action.

## Runtime Discovery & Manifest Flow

To avoid mixing documentation/metadata with governance logic in configuration files, Canon Gate uses an adapter-driven manifest flow:

1.  **Adapters as Capability Sources**: Each adapter exposes a single `get_manifest() -> AdapterManifest` method. It defines the actions it supports, its human-readable description, and its required parameter structure by deriving details from its own inner **Pydantic parameter model** (e.g., `ScriptAdapterParameters`).
2.  **Policies as Governance Sources**: TOML configuration files (`policy.toml` and `adapter_policy.toml`) define the rules (global list of allowed actions, allowed scripts, forbidden SQL keywords).
3.  **Manifest Builder (`generate_manifest`)**: The builder requests the capabilities from each adapter and layers on the policy constraints from configuration files, producing the final public `Manifest` returned by `GET /manifest`.

## Example Manifest Response

A request to `GET /manifest` allows a Runtime Host to dynamically discover the current Runtime Contract. The response will be a JSON object similar to this:

```json
{
  "name": "Canon Gate Policy Manifest",
  "version": "1.0.0",
  "description": "Provides a discoverable, machine-readable overview of the policy surface.",
  "actions": [
    {
      "action": "execute_script",
      "description": "Executes a predefined system script.",
      "adapter": "execute_script_adapter",
      "parameters": [
        {
          "name": "script_name",
          "description": "The name of the script to execute (without the .py extension).",
          "type": "string",
          "required": true,
          "allowed_values": [ "fail", "write_demonstration_artifact", "health_check" ]
        },
        {
          "name": "script_args",
          "description": "A list of arguments to pass to the script.",
          "type": "array",
          "required": false,
          "allowed_values": null
        }
      ],
      "constraints": [
        "The 'script_name' parameter must be one of the following allowed scripts: ['fail', 'write_demonstration_artifact', 'health_check']"
      ]
    },
    {
      "action": "run_query",
      "description": "Runs a read-only SQL query against a mock database.",
      "adapter": "run_query_adapter",
      "parameters": [
        {
          "name": "query",
          "description": "The read-only SQL query to execute.",
          "type": "string",
          "required": true,
          "allowed_values": null
        }
      ],
      "constraints": [
        "The 'query' parameter must not contain forbidden keywords: ['alter', 'delete', 'drop', ...]"
      ]
    }
  ]
}
```
