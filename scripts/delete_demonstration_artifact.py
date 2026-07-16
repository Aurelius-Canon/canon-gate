# scripts/delete_demonstration_artifact.py
from pathlib import Path

def main():
    """
    Deletes the demonstration artifact if it exists.
    This script is INTENTIONALLY NOT included in the adapter's allow list
    to demonstrate an Egress policy denial.
    """
    output_dir = Path(__file__).parent.parent / "demonstration_output"
    artifact_file = output_dir / "canon_gate_demonstration.md"

    if artifact_file.exists():
        artifact_file.unlink()
        print(f"Successfully deleted artifact: {artifact_file}")
    else:
        print("Artifact not found, nothing to delete.")

if __name__ == "__main__":
    main()
