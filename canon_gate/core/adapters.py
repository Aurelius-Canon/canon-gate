from __future__ import annotations
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Dict

if TYPE_CHECKING:
    from .models import ActionProposal, AdapterManifest


class BaseAdapter(ABC):
    """
    The abstract base class for all execution adapters.

    Each adapter is responsible for handling the execution logic for a single,
    specific action type. It is also responsible for describing its own
    capabilities for runtime discovery via a manifest.
    """

    @abstractmethod
    def get_manifest(self) -> "AdapterManifest":
        """
        Returns a manifest describing the adapter's capabilities, including
        the actions it supports and their parameter schemas.
        """
        pass

    @abstractmethod
    def execute(self, proposal: "ActionProposal") -> Dict[str, Any]:
        """
        Executes the validated action.

        Args:
            proposal: The validated ActionProposal object.

        Returns:
            A dictionary containing the results of the execution, which will
            be embedded in the final GateDecision. Must include at least
            a "status" and "message" key.
        """
        pass
