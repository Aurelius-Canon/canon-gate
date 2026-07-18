# Security Policy

Thank you for helping improve the security of Canon Gate.

## Supported Versions

Canon Gate is an actively evolving open-source framework. Security updates will be applied to the most recent supported release.

| Version | Supported |
| ------- | --------- |
| 0.5.x   | ✅ |
| < 0.5.0 | ❌ |

---

## Reporting a Vulnerability

If you believe you have discovered a security vulnerability in Canon Gate, please report it privately rather than opening a public issue.

To report a vulnerability, please use one of the following methods:

1. Use GitHub's **"Report a vulnerability"** feature under the Security tab.
2. Email **contact@aureliuscanon.com**.

We will make every reasonable effort to acknowledge reports promptly, investigate the issue, and coordinate remediation where appropriate.

---

## Responsible Disclosure

We ask that you follow responsible disclosure practices and **do not publicly disclose** vulnerabilities until we have had an opportunity to investigate and address them.

We will work with reporters to coordinate public disclosure once a fix is available whenever possible.

---

# Security Philosophy

Canon Gate is designed around deterministic policy enforcement, explicit governance boundaries, and default-deny behavior.

The framework intentionally separates responsibility between:

- **Runtime Hosts** — reasoning and orchestration
- **Canon Gate** — deterministic policy enforcement
- **Adapters** — execution against downstream systems

This separation helps reduce unintended execution by ensuring that:

- Policy evaluation is explicit and auditable.
- Governance remains independent of execution side effects.
- Runtime Hosts validate probabilistic model output before requesting policy enforcement.
- Execution only occurs after successful policy approval.

---

# Project Scope

Canon Gate is a governance framework and reference implementation.

It is **not** a turnkey security product and does **not** provide production-ready security policies out of the box.

Operators remain responsible for:

- Designing policies appropriate for their environment.
- Securing deployment infrastructure and configuration.
- Implementing secure adapters with appropriate validation, sanitization, bounds checking, and error handling.
- Maintaining the security of downstream APIs, services, databases, and execution environments.
- Applying standard operational security practices appropriate for their deployment.

---

# Reference Implementation Notice

Current policy templates, demonstration adapters, Runtime Hosts, and example configurations are provided as **reference implementations** intended to demonstrate framework concepts.

They should be reviewed, adapted, and hardened before use in production environments.

---

# Canon Gate Provides

Canon Gate is designed to provide:

- Deterministic policy enforcement
- Explicit governance boundaries
- Structured decision flow
- Runtime validation hooks
- Default-deny execution
- Auditability and decision traceability
- Separation between reasoning and enforcement

---

# Canon Gate Does Not Provide

Canon Gate does **not** provide:

- Production-ready security policies
- Secure adapter implementations
- Deployment hardening
- Infrastructure security
- Authentication or authorization for downstream systems
- Adversarial robustness for external reasoning engines
- Complete application security for integrating systems

These responsibilities remain with the deploying organization.

---

Thank you for helping improve the security and reliability of Canon Gate.
