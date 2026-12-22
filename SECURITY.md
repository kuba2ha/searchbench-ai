# Security

Do not publish secrets or exploitable details in public issues. Use GitHub private vulnerability reporting if available; otherwise open an issue asking for a private reporting channel without including details. This is an early-stage project without a guaranteed response SLA.

Use read-only search credentials from environment variables, HTTPS for remote engines, and trusted local configuration files. Benchmarking sends queries to the configured endpoint. Do not benchmark confidential data against untrusted services. No telemetry is implemented.
