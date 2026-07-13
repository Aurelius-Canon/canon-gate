# Canon Gate

Canon Gate is a reference implementation of a policy-enforced execution layer designed to sit between systems that generate structured actions (like LLMs) and the systems that execute them. It provides a deterministic governance layer to ensure that all actions are validated against a clear policy before they are performed.

## Why does it exist?

As AI-driven and autonomous systems become more capable, the need for a "strong middle" layer to govern their actions becomes critical. Canon Gate provides this layer, ensuring that even as agentic systems become more complex, their actions remain constrained by human-defined policy. It separates the *probabilistic* world of AI reasoning from the *deterministic* world of execution.

## How do I experience it? (The Golden Path)

The best way to experience Canon Gate is to run the flagship demonstration, which shows how an external **Runtime Host** uses the **Runtime Protocol** to have its actions governed by Canon Gate. You will observe this entire process live in the **Operator Console**.

This journey has two parts: an **"Allowed"** scenario and a **"Denied"** scenario.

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

Open a **second terminal**. Run the Runtime Host with an objective that policy allows: "Create a project summary."

```bash
python runtime_host/main.py --objective "Create a project summary."
```

Watch the terminal output as the Runtime Host discovers policy, invokes the reasoning engine, and submits a proposal. Then, look at the Operator Console: a new session will appear. Click on it to see the full `GateDecision`, showing the action was **Allowed**. A `project_summary.md` file will be created in the `demonstration_output` directory.

### Step 5 — Run the "Denied" Scenario

Now, run the Runtime Host with an objective that policy will deny: "Shut down the system."

```bash
python runtime_host/main.py --objective "Shut down the system."
```

Again, watch the terminal and the Operator Console. You will see a new session appear, but this time the `GateDecision` will clearly show the action was **Denied** at the Egress stage, with an explanation. No dangerous action is performed.

This is the core value of Canon Gate: deterministic governance of agentic behavior.

## Where do I learn more?

Now that you have seen Canon Gate in action, you can explore the documentation to understand it more deeply. We recommend the following learning path:

1.  **[Core Concepts](./docs/CoreConcepts.md)**: A glossary to establish a shared vocabulary.
2.  **[Runtime Protocol](./docs/RuntimeProtocol.md)**: A detailed explanation of the "how-it-works" for the demo you just ran.
3.  **[Architecture](./docs/Architecture.md)**: A deeper dive into the system's design principles.
4.  **[Adapters](./docs/Adapters.md)**: The guide for extending Canon Gate to connect it to your own tools.
5.  **[Contributing](./docs/Contributing.md)**: Learn how you can help improve the project.
