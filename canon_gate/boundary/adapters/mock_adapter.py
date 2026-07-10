from __future__ import annotations
from typing import TYPE_CHECKING
from pydantic import BaseModel, Field, ValidationError
from canon_gate.core.adapters import BaseAdapter
from canon_gate.core.config import RUN_QUERY_FORBIDDEN_KEYWORDS
from canon_gate.core.models import (
    ActionProposal,
    ActionRejected,
    AdapterAction,
    AdapterManifest,
)

if TYPE_CHECKING:
    from canon_gate.core.models import ActionProposal


class MockAdapterParameters(BaseModel):
    query: str = Field(..., description="The read-only SQL query to execute.")


class MockRunQueryAdapter(BaseAdapter):
    """
    A mock adapter for demonstration purposes. It handles the 'run_query' action
    and performs its own egress validation on the SQL parameters before execution.
    """

    def get_manifest(self) -> AdapterManifest:
        """Returns the manifest describing the adapter's capabilities."""
        return AdapterManifest(
            adapter_name="run_query_adapter",
            actions=[
                AdapterAction.from_pydantic_model(
                    name="run_query",
                    description="Runs a read-only SQL query against a mock database.",
                    model=MockAdapterParameters,
                )
            ],
        )

    def _validate_egress(self, query: str) -> list[str]:
        """
        Performs a final validation check on the SQL query itself.
        This is the Egress Validation step.
        """
        errors = []
        sql_lower = query.lower()
        for keyword in RUN_QUERY_FORBIDDEN_KEYWORDS:
            if keyword in sql_lower:
                errors.append(f"SQL query contains forbidden keyword: '{keyword}'")
        return errors

    def execute(self, proposal: "ActionProposal") -> dict:
        """
        Validates the egress parameters and then simulates executing a SQL query.
        """
        try:
            params = MockAdapterParameters.model_validate(proposal.parameters)
        except ValidationError as e:
            raise ActionRejected(f"Egress validation failed: Invalid parameters: {e}")

        # Perform Egress Validation
        egress_errors = self._validate_egress(params.query)
        if egress_errors:
            raise ActionRejected(f"Egress validation failed: {', '.join(egress_errors)}")

        print("---")
        print(f"[Mock Adapter] INFO: Egress validation passed for action 'run_query'.")
        print(f"[Mock Adapter] INFO: Would execute query against production database: {params.query}")
        print("---")

        return {
            "status": "success",
            "message": "Query was mock-executed successfully after passing egress validation.",
            "query_sent_to_db": params.query,
            "egress_checks_passed": True,
        }
