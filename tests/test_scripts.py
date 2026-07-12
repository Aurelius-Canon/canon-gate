# tests/test_scripts.py
from pathlib import Path
from unittest.mock import patch, mock_open
import sys
import json

# Since scripts are not in a package, we import them dynamically
import importlib.util

# Add scripts directory to path to allow import
scripts_dir = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(scripts_dir))

def import_script(script_name):
    """Helper to import a script from the scripts directory as a module."""
    file_path = scripts_dir / f"{script_name}.py"
    if not file_path.exists():
        raise ImportError(f"Script {script_name}.py not found at {file_path}")
    spec = importlib.util.spec_from_file_location(script_name, file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[script_name] = module
    spec.loader.exec_module(module)
    return module

create_project_summary = import_script("create_project_summary")

# --- Test create_project_summary.py ---

@patch("builtins.open", new_callable=mock_open)
@patch("pathlib.Path.mkdir")
def test_create_project_summary_with_args(mock_mkdir, mock_file):
    """
    Verifies the script with arguments writes the correct content.
    Mocks the file system to prevent side effects.
    """
    objective = "Test Objective with args"
    proposal = {"action": "execute_script", "parameters": {"script_name": "create_project_summary"}}
    proposal_json = json.dumps(proposal)

    with patch.object(sys, "argv", ["create_project_summary.py", objective, proposal_json]):
        create_project_summary.main()

    # Verify mkdir was called on the output directory
    mock_mkdir.assert_called_once_with(exist_ok=True)
    
    # Verify open was called with the correct file path
    mock_file.assert_called_once()
    
    # Get the content that was written to the mock file
    written_content = mock_file().write.call_args[0][0]

    assert "Test Objective with args" in written_content
    assert "execute_script" in written_content
    assert "create_project_summary" in written_content
    assert "Runtime Protocol Summary" in written_content

@patch("builtins.open", new_callable=mock_open)
@patch("pathlib.Path.mkdir")
def test_create_project_summary_no_args(mock_mkdir, mock_file):
    """
    Verifies the script with no arguments writes the correct default content.
    """
    with patch.object(sys, "argv", ["create_project_summary.py"]):
        create_project_summary.main()

    mock_mkdir.assert_called_once_with(exist_ok=True)
    mock_file.assert_called_once()
    written_content = mock_file().write.call_args[0][0]

    assert "Not Provided" in written_content
    assert "N/A" in written_content # Should default action to N/A

# Restore sys.path if it was modified
if str(scripts_dir) in sys.path:
    sys.path.remove(str(scripts_dir))
