# Project Briefing: Canon Gate

- **Goal:** Policy-enforced control layer for LLM-generated actions.
- **Core Architecture:** Two-Phase "Strong Middle" (Ingress/Egress).
  - Details are in `AGENTS.md`.

## Key Resources Map

- **`canon_gate/core/`**: Pure, isolated validation engine.
- **`canon_gate/boundary/`**: API and interaction layer.
- **`policy.toml`**: Ingress Policy (defines allowed actions).
- **`adapter_policy.toml`**: Egress Policy (defines parameter constraints).
- **`AGENTS.md`**: **Your primary technical guide.** Contains detailed architecture, file explanations, and run commands.
- **`README.md`**: The human-facing project documentation.

## Critical Commands

- **Run Dev Server:** `CANON_GATE_ENV="development" uvicorn canon_gate.boundary.main:app --reload`
- **Run Tests:** `pytest`

## Critical Constraint

- **NEVER** log sensitive data from an `ActionProposal`. Use the `decision_id` for tracing.
