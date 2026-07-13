# Contributing

We welcome contributions from the community. Thank you for helping make Canon Gate better.

## Contribution Philosophy

Canon Gate is a reference implementation for deterministic, policy-enforced governance. Our contribution philosophy prioritizes:

-   **Architectural Clarity**: The separation between the `core` (policy engine) and `boundary` (interaction layer) is critical. Changes should respect and enhance this separation.
-   **Correctness and Simplicity**: The system's logic should be easy to understand, test, and verify. Prefer simple, clear code over complex or "clever" solutions.
-   **Security and Stability**: As a security-focused tool, changes should be made with a mindset of maintaining or improving the security posture.
-   **Documentation**: Good documentation is as important as good code. Contributions that improve the docs are highly valued.
-   **Testing**: All new logic should be accompanied by tests to ensure correctness and prevent regressions.

## How to Contribute

The best way to contribute is to find an area you can improve. Good places to start include:

-   **Improving Documentation**: If you find a section of the documentation unclear or incomplete, submitting a pull request with your proposed changes is a great way to help.
-   **Adding Test Cases**: Expanding test coverage for edge cases or untested code paths helps improve the project's robustness.
-   **Reporting Bugs**: If you find a bug, please create a detailed [GitHub Issue](https://github.com/aurelius-enterprise/canon-gate/issues).
-   **Proposing New Features**: If you have an idea for a new feature or adapter, start by opening a GitHub Issue to discuss it with the maintainers.

## Development Workflow

1.  **Fork** the repository on GitHub.
2.  Create a new **branch** for your changes.
3.  **Make your changes** in your local repository.
4.  **Run the test suite** (`pytest`) to ensure all tests pass.
5.  **Commit** your changes and push them to your fork.
6.  Open a **Pull Request** from your fork to the main Canon Gate repository.

We expect all contributors to engage in respectful and constructive collaboration. We look forward to your contributions!

---
## Internal Implementation: State Management

For contributors working on the Canon Gate service itself, it is important to understand how internal state is managed.

Do **NOT** use global mutable registries to register or access adapters. Canon Gate manages adapter state strictly through FastAPI's dependency injection system:

-   **Registration**: Adapters are registered dynamically on startup inside `main.py`'s `lifespan` context, then stored on `app.state.adapter_registry`.
-   **Access**: Endpoints obtain the active registry using the `get_adapter_registry` dependency:
    ```python
    @app.post("/execute")
    def execute_endpoint(
        proposal: ActionProposal,
        adapter_registry: Annotated[Dict, Depends(get_adapter_registry)]
    ):
        return run_execute_flow(proposal, adapter_registry)
    ```

In test suites (`tests/`), use a `pytest` fixture with the `TestClient` context manager. This ensures the app's `lifespan` handler runs and populates the registry correctly for every test run.
