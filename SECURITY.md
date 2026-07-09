# Security Policy

## Supported Versions

Canon Gate is an actively developed open-source reference implementation. Security fixes and updates will be applied to the latest supported release on the `main` branch.

| Version | Supported          |
| ------- | ------------------ |
| 0.2.x   | :white_check_mark: |
| 0.1.x   | :x:                |

## Reporting a Vulnerability

We take all security vulnerabilities seriously. Thank you for taking the time to responsibly disclose your findings.

To report a vulnerability, please do one of the following:

1. Use the **"Report a vulnerability"** feature on GitHub.
2. Email us at **contact@aureliuscanon.com**.

We will make every reasonable effort to acknowledge reports promptly and coordinate remediation where appropriate.

## Responsible Disclosure Expectations

We ask that you follow responsible disclosure practices and **do not** publicly disclose a vulnerability until we have had a reasonable opportunity to investigate and address it. We will work with you to coordinate any public disclosure when appropriate.

## Limitations Disclaimer

Canon Gate is a reference implementation intended to demonstrate policy-enforced execution and runtime governance concepts. It is **not** a turnkey security product.

As described in the `README.md`, production deployments require:

- Environment-specific threat modeling
- Robust policy design
- Secure adapter implementations
- Appropriate authentication and authorization controls
- Ongoing security testing and operational monitoring

While we strive to follow security best practices, this software is provided **"as is"**, without any warranty or guarantee of security, fitness for a particular purpose, or suitability for production environments.
