# Security

## Security Policy

### Supported Versions

Canon Gate is an actively evolving open-source framework. Security updates will be applied to the most recent release on the `main` branch.

| Version | Supported |
| ------- | --------- |
| 0.5.x   | ✅ |
| < 0.5.0 | ❌ |

### Reporting a Vulnerability

We take all security vulnerabilities seriously. Thank you for taking the time to responsibly disclose your findings.

To report a vulnerability, please do one of the following:

1.  Use the **"Report a vulnerability"** feature on GitHub.
2.  Email us at **`contact@aureliuscanon.com`**.

We will make every reasonable effort to acknowledge reports promptly and coordinate remediation where appropriate.

### Responsible Disclosure Expectations

We ask that you follow responsible disclosure practices and **do not** publicly disclose the vulnerability until we have had a chance to address it. We will work with you to coordinate a public announcement.

## Security Notice

Canon Gate is an early-stage open-source framework.

Current validation logic, policy templates, and demonstration adapters are provided as reference implementations and are not intended to be production-hardened security controls.

### Limitations

* simple pattern-based sanitization
* minimal example policies
* no adversarial hardening

---

### Canon Gate provides:

* structured decision flow
* validation hooks
* policy enforcement framework
* audit generation

---

### Canon Gate does NOT provide:

* full prompt injection protection
* guaranteed safe execution
* production-ready policies

---

### Production usage requires:

* environment-specific policy design
* robust validation logic
* threat modeling
* secure adapter implementations
* application-specific security controls

As a reference implementation, Canon Gate is provided "as is" without any warranty of security. While we strive to follow best practices, robust security is a shared responsibility.
