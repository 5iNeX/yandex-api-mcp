# Security policy

Security fixes target the latest stable release. Use [private vulnerability reporting](https://github.com/5iNeX/yandex-api-mcp/security/advisories/new) for suspected vulnerabilities. Include the affected version, transport, operating system, synthetic reproduction and expected impact. Please omit credentials, raw provider responses, private URLs and account identifiers. Revoke exposed credentials immediately.

## Deployment boundaries

- Treat each installation as one trusted account boundary. Profiles and active project selection are shared. Isolate different users and customers in separate instances.
- Keep HTTP on loopback. The server does not authenticate incoming requests. Require an authenticated TLS proxy or private tunnel for remote access. Origin checks alone cannot authenticate clients.
- Grant minimal scopes. Public tools can read sensitive data, consume quota, export local dashboards and change local session state. Inspect agent requests and treat provider text as untrusted input.
- Keep token files private, restrict backup access and exclude state, secrets and environment files from builds. Never attach raw logs to an issue.
- Review dependency alerts on each release. The pinned Python TAPI packages require orjson, whose 3.13.0 release has unresolved advisories PYSEC-2026-4403 through 4406. Both adapters use the Python standard JSON codec in this server. Regression tests exercise request and response conversion with the native functions disabled. Scanners will still detect the installed transitive dependency. Reassess the workaround when upgrading TAPI.
