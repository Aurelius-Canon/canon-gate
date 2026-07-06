from __future__ import annotations
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Dict, Any

if TYPE_CHECKING:
    from .models import ActionProposal


class ActionRejected(Exception):
    """
    Custom exception raised by an adapter when it rejects an action
    during Egress validation.
    """
    pass


class BaseAdapter(ABC):
    """
    The abstract base class for all execution adapters.

    Each adapter is responsible for handling the execution logic for a single,
    specific action type.
    """
    action_name: str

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
