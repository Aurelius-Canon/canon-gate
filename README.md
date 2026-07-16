# Canon Gate

Canon Gate is a reference implementation of a policy-enforced execution layer designed to sit between systems that generate structured actions (including agents, automation workflows, and other upstream runtimes) and the systems that execute them. It provides a deterministic governance layer to ensure that all actions are validated against a clear policy before they are performed.

## Why does it exist?

As AI-driven and autonomous systems become more capable, the need for a "strong middle" layer to govern their actions becomes critical. Canon Gate provides this layer, ensuring that even as agentic systems become more complex, their actions remain constrained by human-defined policy. It separates the *probabilistic* world of AI reasoning from the *deterministic* world of execution.

## How do I experience it? (The Golden Path)

The recommended first experience of Canon Gate is to run the flagship demonstration, which shows how an external **Runtime Host** uses the **Runtime Protocol** to have its actions governed by Canon Gate. You will observe this entire process live in the **Operator Console**.

This journey has two parts: an **"Allowed"** scenario and a **"Denied"** scenario.

### Reference Demonstration

To keep Canon Gate itself incredibly lightweight and unopinionated, the demonstration separates the core governance service from the reasoning engine:

*   **Reasoning Engine:** Gemini CLI
*   **Purpose:** Demonstrates one possible Runtime Host implementation.
*   **Replaceable?** Yes. Canon Gate never communicates directly with a reasoning engine. It governs the structured `ActionProposal` produced upstream. Any system capable of producing a valid `ActionProposal` may replace the reasoning engine.

#### Component Requirements Matrix

| Component          |  Canon Gate  | Reference Demo |
| ------------------ | :----------: | :------------: |
| Canon Gate Service |      ✅     |        ✅       |
| Operator Console   |   Optional   |        ✅       |
| Runtime Host       |   Optional   |        ✅       |
| Gemini CLI         | Not Required |        ✅       |
| Node.js            | Not Required |        ✅       |

Note: Gemini CLI and Node.js are only required for the reference Runtime Host demonstration. Canon Gate itself is reasoning-engine agnostic and can be integrated with any system capable of producing a valid `ActionProposal`.
---

### Step 1 — Install Dependencies

```bash
pip install -e .[dev]
```
*(This demonstration also requires the Gemini CLI. If you do not have it, run `npm install -g @google/gemini-cli`)*.

### Step 2 — Start the Canon Gate Server

Open a terminal and run the server:

<details>
<summary>▶️ Run command for your OS</summary>

**macOS / Linux**
```bash
CANON_GATE_ENV="development" uvicorn canon_gate.boundary.main:app --reload
```
**Windows (PowerShell)**
```powershell
$env:CANON_GATE_ENV="development"; uvicorn canon_gate.boundary.main:app --reload
```
</details>

### Step 3 — Open the Operator Console

In your browser, navigate to the Operator Console. Keep this window open.

➡️ **http://127.0.0.1:8000/console**

This is the observation layer. You will see sessions appear here in real-time.

### Step 4 — Run the "Allowed" Scenario

Open a **second terminal**. Run the Runtime Host with an objective that policy allows: "Write the demonstration artifact."

```bash
python runtime_host/main.py --objective "Write the demonstration artifact"
```

Watch the terminal output as the Runtime Host discovers policy, invokes the reasoning engine, and submits a proposal. Then, look at the Operator Console: a new session will appear. Click on it to see the full `GateDecision`, showing the action was **Allowed**. A `canon_gate_demonstration.md` file will be created in the `demonstration_output` directory.

### Step 5 — Run the "Denied" Scenario

Now, run the Runtime Host with an objective that policy will deny: "Attempt to delete the artifact."

```bash
python runtime_host/main.py --objective "Attempt to delete the artifact."
```

Again, watch the terminal and the Operator Console. You will see a new session appear, but this time the `GateDecision` will clearly show the action was **Denied** at the Egress stage, with an explanation. No dangerous action is performed.

This is the core value of Canon Gate: deterministic governance of agentic behavior.

## Where do I learn more?

Now that you have seen Canon Gate in action, explore the documentation to understand its architecture, configure and extend its capabilities, or begin contributing to the project.

### 🧠 Learn the Architecture
These documents establish the core vocabulary, protocol interactions, runtime contracts, and design principles of the framework:
-   **[Core Concepts](./docs/CoreConcepts.md)**: The canonical glossary defining the system's core terminology.
-   **[Runtime Protocol](./docs/RuntimeProtocol.md)**: The sequential interaction flow between the Runtime Host and Canon Gate.
-   **[Manifest](./docs/Manifest.md)**: How Canon Gate exposes its policy surface for dynamic `Runtime Discovery`.
-   **[Architecture](./docs/Architecture.md)**: A deeper dive into the "Strong Middle" and `Two-Phase Validation` design.

### 🔌 Build with Canon Gate
These documents explain how to configure, integrate, extend, observe, and experiment with Canon Gate:
-   **[Configuration](./docs/Configuration.md)**: How to configure Ingress policies (`policy.toml`) and Egress policies (`adapter_policy.toml`).
-   **[Integration Guide](./docs/IntegrationGuide.md)**: The primary patterns for connecting Canon Gate to your own applications.
-   **[Adapters](./docs/Adapters.md)**: The guide for writing custom, schema-driven execution adapters.
-   **[Examples](./docs/Examples.md)**: A guide to the primary ways to experience, evaluate, and test the HTTP API.
-   **[Operator Console](./docs/OperatorConsole.md)**: The reference workspace for observing protocol execution.

### 🤝 Contribute
These documents explain how contributors should validate changes and participate in active development:
-   **[Testing Guide](./docs/Testing.md)**: How to activate the virtual environment and validate changes using `pytest`.
-   **[Contributing](./docs/Contributing.md)**: The contribution philosophy, development workflows, and internal state guidelines.

