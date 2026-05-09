from __future__ import annotations
import pytest
from canon_gate.core.models import GateDecision
from canon_gate.boundary.decorator import protected_by_canon_gate

# 1. Define a simple function to be decorated for our tests
@protected_by_canon_gate(action_type="run_special_report")
def generate_test_report(user: str, quarter: str):
    """A test function that returns a simple dictionary."""
    return {"status": "success", "user": user, "quarter": quarter}

def test_decorator_allowed(monkeypatch):
    """
    Tests that the decorator allows the function to execute when the
    action type is in the allowed list.
    """
    # Arrange: Allow the specific action type for our test function
    monkeypatch.setattr("canon_gate.core.policy.ALLOWED_ACTIONS", {"run_special_report"})
    
    # Act: Call the decorated function
    result = generate_test_report(user="testuser", quarter="Q2")
    
    # Assert: The original function's result is returned
    assert isinstance(result, dict)
    assert result["status"] == "success"
    assert result["user"] == "testuser"

def test_decorator_denied(monkeypatch):
    """
    Tests that the decorator blocks the function and returns a GateDecision
    when the action type is NOT in the allowed list.
    """
    # Arrange: Ensure the action type is not in the allowed list
    monkeypatch.setattr("canon_gate.core.policy.ALLOWED_ACTIONS", {"some_other_action"})
    
    # Act: Call the decorated function
    result = generate_test_report(user="testuser", quarter="Q2")
    
    # Assert: A GateDecision object is returned, indicating a block
    assert isinstance(result, GateDecision)
    assert result.allowed is False
    assert result.source == "decorator"
    assert "Action 'run_special_report' is not in the configured list of allowed actions" in result.errors[0]
