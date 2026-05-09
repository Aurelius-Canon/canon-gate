from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from canon_gate.core.models import GateDecision

# This basic configuration sends structured JSON logs to stdout.
# In a real application, you would configure handlers to route this
# to a dedicated logging service or file.
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)


def log_denial(decision: "GateDecision"):
    """
    Logs a denied GateDecision in a structured JSON format.

    This creates a critical audit trail for security and review purposes.
    """
    if decision.allowed:
        # This function is specifically for logging denials.
        return

    log_data = {
        "event": "action_denied",
        "decision_id": decision.decision_id,
        "timestamp": decision.timestamp.isoformat(),
        "source": decision.source,
        "action": decision.action,
        "allowed": decision.allowed,
        "errors": decision.errors,
        "failed_checks": decision.failed_checks,
    }

    # The use of json.dumps creates a structured, machine-readable log entry.
    logger.info(json.dumps(log_data))
