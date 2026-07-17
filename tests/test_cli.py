import pytest
from typer.testing import CliRunner
from pathlib import Path
from canon_gate.cli import app

runner = CliRunner()

def test_cli_init_creates_files(tmp_path, monkeypatch):
    """
    Verifies that 'canon-gate init' creates local policy.toml and adapter_policy.toml files.
    """
    # Use monkeypatch to run inside tmp_path as cwd
    monkeypatch.chdir(tmp_path)
    
    # Run command
    result = runner.invoke(app, ["init"])
    assert result.exit_code == 0
    assert "Initialized Canon Gate project" in result.stdout
    assert "policy.toml" in result.stdout
    assert "adapter_policy.toml" in result.stdout
    
    # Check that files exist in the temp directory
    policy_file = tmp_path / "policy.toml"
    adapter_file = tmp_path / "adapter_policy.toml"
    assert policy_file.is_file()
    assert adapter_file.is_file()
    
    # Check contents for the example warning header
    policy_content = policy_file.read_text(encoding="utf-8")
    assert "Canon Gate Example Policy" in policy_content
    assert "This file is provided as a demonstration template." in policy_content


def test_cli_init_refuses_to_overwrite(tmp_path, monkeypatch):
    """
    Verifies that 'canon-gate init' refuses to overwrite existing files without --force.
    """
    monkeypatch.chdir(tmp_path)
    
    # Create an existing file
    existing_policy = tmp_path / "policy.toml"
    existing_policy.write_text("existing content", encoding="utf-8")
    
    # Run without --force
    result = runner.invoke(app, ["init"])
    assert result.exit_code == 1
    assert "Project initialization aborted" in result.stdout
    assert "already exist" in result.stdout
    
    # Verify file content was NOT changed
    assert existing_policy.read_text(encoding="utf-8") == "existing content"


def test_cli_init_force_overwrites(tmp_path, monkeypatch):
    """
    Verifies that 'canon-gate init --force' successfully overwrites existing files.
    """
    monkeypatch.chdir(tmp_path)
    
    # Create an existing file
    existing_policy = tmp_path / "policy.toml"
    existing_policy.write_text("existing content", encoding="utf-8")
    
    # Run with --force
    result = runner.invoke(app, ["init", "--force"])
    assert result.exit_code == 0
    assert "Initialized Canon Gate project" in result.stdout
    
    # Verify file content WAS changed
    assert existing_policy.read_text(encoding="utf-8") != "existing content"
    assert "Canon Gate Example Policy" in existing_policy.read_text(encoding="utf-8")
