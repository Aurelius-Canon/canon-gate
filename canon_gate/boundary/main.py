import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Dict
import json
from importlib import metadata, resources
import toml

from fastapi import Depends, FastAPI, Request, status

from fastapi.responses import JSONResponse, HTMLResponse

# --- Core Imports ---
from canon_gate.core.policy import validate_agent_output
from canon_gate.core.models import ActionProposal, GateDecision, Manifest
from canon_gate.core.adapters import BaseAdapter
from canon_gate.core.orchestration import run_execute_flow
from canon_gate.core.manifest_generator import generate_manifest

# --- Boundary Imports ---
from .audit import log_denial
from .audit import logger as audit_logger

from .adapters import MockRunQueryAdapter, ScriptAdapter
from operator_console.main import router as console_router, SESSIONS_DIR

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

def get_version() -> str:
    """Reads the package version from metadata, with fallbacks for development."""
    try:
        # Primary method: For installed packages
        return metadata.version("canon-gate")
    except metadata.PackageNotFoundError:
        # Fallback for local development: read from pyproject.toml
        try:
            pyproject_path = Path(__file__).parent.parent.parent / "pyproject.toml"
            with open(pyproject_path, "r") as f:
                data = toml.load(f)
            return data["project"]["version"]
        except (FileNotFoundError, KeyError):
            # Final fallback if all else fails
            return "0.0.0-dev"

_VERSION = get_version()

def get_adapter_registry(request: Request) -> Dict[str, BaseAdapter]:
    """Dependency to get the adapter registry from the app state."""
    return request.app.state.adapter_registry

def create_app(env: str | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Create the adapter registry on startup and store it in the app state
        app.state.adapter_registry = register_adapters()

        # Ensure the directory for operator sessions exists in the user's app data dir
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)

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
            "endpoints": ["/validate_output", "/execute", "/manifest"],
        }
        if actual_env == "development":
            endpoints["message"] = "Canon Gate Framework running (Development Mode)"
            endpoints["operator_console"] = "/console"
        return endpoints

    @app.get("/console", response_class=HTMLResponse)
    def serve_console():
        """Serves the Operator Console main page from package resources."""
        try:
            content = resources.files('operator_console.static').joinpath('console.html').read_text()
            return HTMLResponse(content)
        except (ModuleNotFoundError, FileNotFoundError):
            return HTMLResponse("<h1>Error: Operator Console not found.</h1>", status_code=500)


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

    return app

app = create_app()
