import uvicorn
import typer
from typing_extensions import Annotated

# --- CLI Description & Onboarding ---
CLI_DESCRIPTION = """
**Canon Gate**

A reference implementation of deterministic runtime governance for AI agents and automated systems.
"""

CLI_QUICK_START = """
**Quick Start**

1. Create the example policy configuration:
   `canon-gate init`

2. Start the Canon Gate runtime in another terminal:
   `canon-gate serve`

3. Execute the reference governed workflow:
   `canon-gate demo`
"""

# --- Typer App Initialization ---
app = typer.Typer(
    rich_markup_mode="markdown",
    help=CLI_DESCRIPTION,
    epilog=CLI_QUICK_START,
    add_completion=False, # Simplifies the help menu
)

@app.command()
def serve(
    host: Annotated[str, typer.Option(help="The host to bind the server to.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(help="The port to run the server on.")] = 8000,
    console: Annotated[bool, typer.Option("--console/--no-console", help="Launch the Operator Console in a browser.")] = True,
):
    """
    Starts the Canon Gate server and optionally launches the console.
    """
    url = f"http://{host}:{port}"
    print(f"Canon Gate server starting on {url}")

    if console:
        print(f"Launching Operator Console in your browser: {url}/console")
        typer.launch(f"{url}/console")
    
    from canon_gate.boundary.main import app as fastapi_app
    uvicorn.run(fastapi_app, host=host, port=port)

@app.command()
def demo():
    """
    Runs the full, orchestrated reference demonstration.
    """
    from canon_gate.demo import run_full_demo
    run_full_demo()

@app.command()
def init(
    force: Annotated[bool, typer.Option("--force", "-f", help="Overwrite existing policy.toml and adapter_policy.toml files if they exist.")] = False
):
    """
    Initializes a new Canon Gate project with example policy templates.
    """
    from importlib import resources
    from pathlib import Path
    
    policy_dest = Path.cwd() / "policy.toml"
    adapter_dest = Path.cwd() / "adapter_policy.toml"
    
    # 1. Checks if files exist
    if not force:
        exists_files = []
        if policy_dest.exists():
            exists_files.append("policy.toml")
        if adapter_dest.exists():
            exists_files.append("adapter_policy.toml")
        
        if exists_files:
            print(f"❌ ERROR: Project initialization aborted.")
            print(f"The following configuration files already exist: {', '.join(exists_files)}")
            print("Use --force (or -f) to overwrite them.")
            raise typer.Exit(code=1)
            
    # 2. Load templates from package resources
    try:
        policy_content = resources.files("canon_gate.resources").joinpath("policy.example.toml").read_text(encoding="utf-8")
        adapter_content = resources.files("canon_gate.resources").joinpath("adapter_policy.example.toml").read_text(encoding="utf-8")
    except Exception as e:
        print(f"❌ ERROR: Failed to load packaged templates: {e}")
        raise typer.Exit(code=1)
        
    # 3. Write templates to destination
    try:
        policy_dest.write_text(policy_content, encoding="utf-8")
        adapter_dest.write_text(adapter_content, encoding="utf-8")
    except Exception as e:
        print(f"❌ ERROR: Failed to write policy files to current directory: {e}")
        raise typer.Exit(code=1)
        
    print("canon-gate init\n")
    print("↓\n")
    print("Initialized Canon Gate project.")
    print("Created:")
    print("    policy.toml")
    print("    adapter_policy.toml")

if __name__ == "__main__":
    app()
