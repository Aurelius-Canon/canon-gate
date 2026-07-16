# scripts/write_demonstration_artifact.py
from pathlib import Path

def main():
    """
    Creates a minimal demonstration artifact to prove that execution occurred.
    """
    content = """
# Canon Gate Demonstration

This file was produced by the reference ScriptAdapter after the proposed action successfully passed Runtime Enforcement.

The artifact should be intentionally minimal.

It is evidence of governed execution—not an AI-generated document.
"""
    output_dir = Path(__file__).parent.parent / "demonstration_output"
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / "canon_gate_demonstration.md"

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(content.strip())
    
    print(f"Successfully created demonstration artifact at: {output_file.relative_to(Path.cwd())}")

if __name__ == "__main__":
    main()
