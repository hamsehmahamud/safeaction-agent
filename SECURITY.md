# Security

- This library runs locally. It makes no network calls and sends no telemetry.
- The optional SQLite store keeps action type, amount, currency, status,
  timestamps and a SHA-256 hash of the payload. It does not store message
  bodies or secrets. Protect the database file like any business record.
- Secret scanning is a safety net based on common patterns. It is not a
  substitute for a secret manager, provider-side key restrictions, or
  rotating a key that has leaked. If a real key appears in output or logs,
  rotate it immediately.
- To report a vulnerability, open a GitHub issue with a minimal
  reproduction using fake values only — never a real credential.
