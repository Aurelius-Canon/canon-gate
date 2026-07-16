# operator_console/main.py
"""
The backend service for the Operator Console.

This module provides the API endpoints for the Operator Console to observe
Runtime Protocol sessions. It receives completed session data from the
Runtime Host and serves it to the frontend UI.

Persistence is handled by storing each session as a separate JSON file.
"""
from fastapi import APIRouter, Request, HTTPException
from typing import List
from pathlib import Path
import json
import typer

from .models import RuntimeSession

# --- Configuration ---
APP_NAME = "canon-gate"
SESSIONS_DIR = Path(typer.get_app_dir(APP_NAME)) / "sessions"
MAX_SESSIONS_TO_RETURN = 20

# --- API Router ---
router = APIRouter()

@router.post("/console/sessions", status_code=202)
async def receive_session(session: RuntimeSession):
    """
    Receives a completed RuntimeSession from a Runtime Host and saves it
    to the filesystem as a JSON file.
    """
    file_path = SESSIONS_DIR / f"{session.session_id}.json"
    try:
        # Ensure the directory exists
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        # Use model_dump_json for direct, efficient serialization
        file_path.write_text(session.model_dump_json(indent=2))
    except IOError as e:
        # Handle potential file system errors
        raise HTTPException(status_code=500, detail=f"Failed to write session file: {e}")

    return {"status": "session received"}


@router.get("/console/sessions", response_model=List[RuntimeSession])
async def get_sessions():
    """
    Returns a list of the most recent operator sessions by reading from
    the filesystem.
    """
    try:
        # List all .json files in the sessions directory
        session_files = sorted(
            SESSIONS_DIR.glob("*.json"),
            key=lambda f: f.stat().st_mtime,
            reverse=True
        )

        sessions: List[RuntimeSession] = []
        for file_path in session_files[:MAX_SESSIONS_TO_RETURN]:
            try:
                # The frontend only needs the list, so no need to parse JSON here.
                # Let's read and parse to validate the model.
                sessions.append(RuntimeSession.model_validate_json(file_path.read_text()))
            except Exception:
                # Skip corrupted or invalid session files
                continue
        
        return sessions

    except IOError as e:
        raise HTTPException(status_code=500, detail=f"Failed to read sessions directory: {e}")


@router.get("/console/sessions/{session_id}", response_model=RuntimeSession)
async def get_session_by_id(session_id: str):
    """
    Returns the full details for a single operator session by its ID
    by reading the corresponding JSON file.
    """
    # Basic security check to prevent path traversal
    if "/" in session_id or "\\" in session_id:
        raise HTTPException(status_code=400, detail="Invalid session ID format.")

    file_path = SESSIONS_DIR / f"{session_id}.json"

    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        # model_validate_json is a robust way to parse and validate
        return RuntimeSession.model_validate_json(file_path.read_text())
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read or parse session file: {e}")
