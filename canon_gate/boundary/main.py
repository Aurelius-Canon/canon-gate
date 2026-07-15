import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Dict
import json

from fastapi import Depends, FastAPI, Request, status

from fastapi.responses import JSONResponse, FileResponse

# --- Core Imports ---
from canon_gate.core.sanitize import SanitizeRequest, sanitize_text
from canon_gate.core.policy import validate_agent_output
from canon_gate.core.models import ActionProposal, GateDecision, Manifest
from canon_gate.core.adapters import BaseAdapter
from canon_gate.core.orchestration import run_execute_flow
from canon_gate.core.manifest_generator import generate_manifest

# --- Boundary Imports ---
from .audit import log_denial
from .audit import logger as audit_logger

from .adapters import MockRunQueryAdapter, ScriptAdapter
from operator_console.main import router as console_router

from contextlib import asynccontextmanager

# --- Adapter Registry (Boundary-level concern) ---

def register_adapters() -> Dict[str, BaseAdapter]:
    """Initializes and registers all available adapters."""
    registry = {}
    adapters_to_register = [MockRunQueryAdapter(), ScriptAdapter()]

    for adapter in adapters_to_register:
        manifest = adapter.get_manifest()
        for action in manifest.actions:
            if action.name in registry:
                logging.warning(
                    f"Action '{action.name}' is already registered. Overwriting with adapter '{manifest.adapter_name}'."
                )
            registry[action.name] = adapter
            logging.info(
                f"Registered action '{action.name}' to adapter '{manifest.adapter_name}'"
            )
    return registry

# --- FastAPI Application Factory ---

_VERSION = "unknown"

def get_adapter_registry(request: Request) -> Dict[str, BaseAdapter]:
    """Dependency to get the adapter registry from the app state."""
    return request.app.state.adapter_registry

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
        # Create the adapter registry on startup and store it in the app state
        app.state.adapter_registry = register_adapters()

        # Ensure the directory for operator sessions exists
        sessions_dir = Path("sessions")
        sessions_dir.mkdir(exist_ok=True)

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
    app.include_router(console_router)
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
            "endpoints": ["/sanitize", "/validate_output", "/execute", "/manifest"],
        }
        if actual_env == "development":
            endpoints["message"] = "Canon Gate Framework running (Development Mode)"
            endpoints["demo_endpoints"] = ["/ui/instruct"]
            endpoints["interactive_demo"] = "/demo_ui"
            endpoints["operator_console"] = "/console"
        return endpoints

    @app.get("/console", response_class=FileResponse)
    def serve_console():
        """Serves the Operator Console main page."""
        return "operator_console/static/console.html"

    @app.get("/manifest", response_model=Manifest, tags=["Runtime Discovery"])
    def get_manifest(
        adapter_registry: Annotated[Dict, Depends(get_adapter_registry)]
    ) -> Manifest:
        """
        Provides a discoverable, machine-readable overview of the actions
        and parameters governed by this Canon Gate instance.
        """
        return generate_manifest(adapter_registry)
    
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
    def execute_endpoint(
        proposal: ActionProposal,
        adapter_registry: Annotated[Dict, Depends(get_adapter_registry)],
    ) -> GateDecision:
        return run_execute_flow(proposal, adapter_registry)

    if actual_env == "development":
        @app.get("/demo_ui")
        def serve_demo_ui():
            return FileResponse("static/index.html")
            
        from . import demo_ui_routes
        app.include_router(demo_ui_routes.router, prefix="/ui", tags=["demo_ui"])

    return app

app = create_app()
