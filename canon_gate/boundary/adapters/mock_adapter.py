from __future__ import annotations
from typing import TYPE_CHECKING
from canon_gate.core.adapters import BaseAdapter
from canon_gate.core.config import RUN_QUERY_FORBIDDEN_KEYWORDS

if TYPE_CHECKING:
    from canon_gate.core.models import ActionProposal


class MockRunQueryAdapter(BaseAdapter):
    """
    A mock adapter for demonstration purposes. It handles the 'run_query' action
    and performs its own egress validation on the SQL parameters before execution.
    """
    action_name = "run_query"

    def _validate_egress(self, sql: str) -> list[str]:
        """
        Performs a final validation check on the SQL query itself.
        This is the Egress Validation step.
        """
        errors = []
        sql_lower = sql.lower()
        for keyword in RUN_QUERY_FORBIDDEN_KEYWORDS:
            if keyword in sql_lower:
                errors.append(f"SQL query contains forbidden keyword: '{keyword}'")
        return errors

    def execute(self, proposal: "ActionProposal") -> dict:
        """
        Validates the egress parameters and then simulates executing a SQL query.
        """
        sql = proposal.parameters.get("sql", "")
        if not sql:
            raise ValueError("SQL parameter is missing from the proposal.")

        # Perform Egress Validation
        egress_errors = self._validate_egress(sql)
        if egress_errors:
            # In a real adapter, you would raise a specific exception here
            # that the main /execute endpoint can catch and handle.
            # For this example, we'll raise a generic ValueError.
            raise ValueError(f"Egress validation failed: {', '.join(egress_errors)}")

        print("---")
        print(f"[Mock Adapter] INFO: Egress validation passed for action '{self.action_name}'.")
        print(f"[Mock Adapter] INFO: Would execute query against production database: {sql}")
        print("---")

        return {
            "status": "success",
            "message": "Query was mock-executed successfully after passing egress validation.",
            "query_sent_to_db": sql,
            "egress_checks_passed": True
        }
