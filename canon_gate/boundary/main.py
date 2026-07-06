import os
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, FileResponse

# --- Core Imports ---
from canon_gate.core.sanitize import SanitizeRequest, sanitize_text
from canon_gate.core.policy import validate_agent_output
from canon_gate.core.models import ActionProposal, GateDecision
from canon_gate.core.adapters import BaseAdapter
from canon_gate.core.orchestration import run_execute_flow

# --- Boundary Imports ---
from .audit import log_denial
from .audit import logger as audit_logger
from .adapters import MockRunQueryAdapter, ScriptAdapter

from contextlib import asynccontextmanager

# --- Adapter Registry (Boundary-level concern) ---
ADAPTER_REGISTRY: dict[str, BaseAdapter] = {}

def register_adapters():
    """Initializes and registers all available adapters."""
    # Register Mock Adapter
    mock_adapter = MockRunQueryAdapter()
    ADAPTER_REGISTRY[mock_adapter.action_name] = mock_adapter
    logging.info(f"Registered adapter: '{mock_adapter.action_name}'")

    # Register Script Adapter
    script_adapter = ScriptAdapter()
    ADAPTER_REGISTRY[script_adapter.action_name] = script_adapter
    logging.info(f"Registered adapter: '{script_adapter.action_name}'")

# --- FastAPI Application Factory ---

_VERSION = "unknown"

def create_app(env: str | None = None) -> FastAPI:
    global _VERSION
    _PROJECT_ROOT = Path(__file__).parent.parent.parent
    _PYPROJECT_TOML_PATH = _PROJECT_ROOT / "pyproject.toml"
    try:
        with open(_PYPROJECT_TOML_PATH, "r") as f:
            for line in f:
                if line.startswith("version = "):
                    _VERSION = line.split("=")[1].strip().strip('"')
                    break
    except Exception:
        pass
        
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # The TestClient does not run the lifespan handler by default.
        # We register adapters here for the live server, but tests need to handle it.
        register_adapters()
        environment = os.getenv("CANON_GATE_ENV", "production")
        startup_log_data = {
            "event": "service_startup",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "version": _VERSION,
            "environment": environment,
            "message": "Canon Gate service started.",
        }
        audit_logger.info(json.dumps(startup_log_data))
        yield

    app = FastAPI(title="Canon Gate Framework", version=_VERSION, lifespan=lifespan)
    actual_env = env or os.getenv("CANON_GATE_ENV", "production")

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        error_log_data = {"event": "unhandled_exception", "message": str(exc)}
        audit_logger.error(json.dumps(error_log_data))
        return JSONResponse(status_code=500, content=error_log_data)

    @app.get("/")
    def root() -> dict:
        endpoints = {
            "message": "Canon Gate Framework operational.",
            "endpoints": ["/sanitize", "/validate_output", "/execute"],
        }
        if actual_env == "development":
            endpoints["message"] = "Canon Gate Framework running (Development Mode)"
            endpoints["demo_endpoints"] = ["/ui/instruct"]
            endpoints["interactive_demo"] = "/demo_ui"
        return endpoints
    
    @app.post("/validate_output", response_model=GateDecision)
    def validate_output_endpoint(proposal: ActionProposal) -> GateDecision:
        result = validate_agent_output(proposal)
        decision = GateDecision(
            source="validate",
            action=result.action,
            proposal=proposal,
            allowed=result.allowed,
            errors=result.errors,
            passed_checks=result.passed_checks,
            failed_checks=result.failed_checks,
            execution=None,
        )
        if not decision.allowed:
            log_denial(decision)
        return decision

    @app.post("/execute", response_model=GateDecision)
    def execute_endpoint(proposal: ActionProposal) -> GateDecision:
        return run_execute_flow(proposal, ADAPTER_REGISTRY)

    if actual_env == "development":
        @app.get("/demo_ui")
        def serve_demo_ui():
            return FileResponse("static/index.html")
            
        from . import demo_ui_routes
        app.include_router(demo_ui_routes.router, prefix="/ui", tags=["demo_ui"])

    return app

app = create_app()
