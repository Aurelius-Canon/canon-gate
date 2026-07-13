# Security Policy

## Reporting Security Issues

If you believe you have discovered a security vulnerability in Canon Gate, please report it privately rather than opening a public issue.

To report a vulnerability, please do one of the following:
1. Use GitHub's private **"Report a vulnerability"** feature under the Security tab.
2. Email us privately at **`contact@aureliuscanon.com`**.

We will make every reasonable effort to acknowledge reports promptly and coordinate remediation where appropriate.

## Security Philosophy

Canon Gate is designed around deterministic policy enforcement, default-deny behavior, and clear ownership boundaries between orchestration (the Host), governance (the Gate), and execution (Adapters). 

These architectural principles reduce the risk of unintended execution by ensuring that:
-   Policy evaluation is entirely explicit and auditable.
-   Concerns are decoupled, keeping policy authority independent of execution side effects.

## Project Scope

Canon Gate is a reference implementation. It is not a turnkey security product, and it is not intended to provide production-hardened security policies out of the box.

Operators remain responsible for:
-   **Policy Design**: Designing robust Ingress and Egress policies appropriate for their specific domain.
-   **Deployment Configuration**: Securing the deployment environment and managing policy files safely.
-   **Adapter Implementation**: Implementing secure adapters with appropriate sanitization, bounds checking, and error handling.
-   **Downstream System Security**: Maintaining standard security controls for all downstream tools, APIs, and databases.

## Additional Security Documentation

For a deeper discussion of Canon Gate's security architecture, limitations, threat modeling, and production deployment considerations, see the canonical engineering documentation:

➡️ **[docs/Security.md](./docs/Security.md)**
