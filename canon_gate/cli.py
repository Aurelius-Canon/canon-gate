import uvicorn
import typer
from typing_extensions import Annotated

from canon_gate.boundary.main import app as fastapi_app
from canon_gate.demo import run_full_demo

app = typer.Typer()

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

    uvicorn.run(fastapi_app, host=host, port=port)

@app.command()
def demo():
    """
    Runs the full, orchestrated reference demonstration.
    """
    run_full_demo()

if __name__ == "__main__":
    app()
