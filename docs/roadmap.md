# Roadmap

These are proposed priorities. Track implementation in [issues](https://github.com/5iNeX/yandex-api-mcp/issues) and shipped changes in the [changelog](../CHANGELOG.md).

1. **Client interoperability.** Exercise initialization, discovery, cancellation and reconnects against a wider range of SDK and client versions. Record transport-specific limitations with reproducible tests.
2. **API reliability.** Expand sanitized fixtures for report queues, pagination, quota responses and revoked permissions across the six services. Keep live probes opt-in.
3. **Deployment and maintenance.** Test upgrades and rollback with synthetic profiles and rotated credentials. Add checks for drift between provider schemas and the [public catalog](tools.md).

New tools require an approved proposal, read-only policy review and offline regression coverage. Keep commercial extensions outside the public distribution.
