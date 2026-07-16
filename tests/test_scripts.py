# tests/test_scripts.py
from pathlib import Path
from unittest.mock import patch, mock_open, MagicMock
import sys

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

write_demonstration_artifact = import_script("write_demonstration_artifact")
delete_demonstration_artifact = import_script("delete_demonstration_artifact")

# --- Test write_demonstration_artifact.py ---

@patch("builtins.open", new_callable=mock_open)
@patch("pathlib.Path.mkdir")
def test_write_demonstration_artifact(mock_mkdir, mock_file):
    """
    Verifies that write_demonstration_artifact.py creates a minimal
    demonstration artifact file with the expected simple contents.
    """
    write_demonstration_artifact.main()

    # Verify mkdir was called on the output directory
    mock_mkdir.assert_called_once_with(exist_ok=True)
    
    # Verify open was called with the correct file path
    mock_file.assert_called_once()
    
    # Get the content that was written to the mock file
    written_content = mock_file().write.call_args[0][0]

    assert "# Canon Gate Demonstration" in written_content
    assert "successfully passed Runtime Enforcement" in written_content
    assert "evidence of governed execution" in written_content


# --- Test delete_demonstration_artifact.py ---

@patch("pathlib.Path.unlink")
@patch("pathlib.Path.exists")
def test_delete_demonstration_artifact_exists(mock_exists, mock_unlink):
    """
    Verifies that delete_demonstration_artifact.py deletes the file when it exists.
    """
    mock_exists.return_value = True

    delete_demonstration_artifact.main()

    mock_exists.assert_called_once()
    mock_unlink.assert_called_once()


@patch("pathlib.Path.unlink")
@patch("pathlib.Path.exists")
def test_delete_demonstration_artifact_not_exists(mock_exists, mock_unlink):
    """
    Verifies that delete_demonstration_artifact.py does nothing when the file does not exist.
    """
    mock_exists.return_value = False

    delete_demonstration_artifact.main()

    mock_exists.assert_called_once()
    mock_unlink.assert_not_called()


# Restore sys.path if it was modified
if str(scripts_dir) in sys.path:
    sys.path.remove(str(scripts_dir))
