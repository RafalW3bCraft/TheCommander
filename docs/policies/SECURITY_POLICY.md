# Security Policy

**Last updated:** 2026-12-21

## Controls
- Argon2 password hashing; opaque server-side sessions; session expiry and revocation.
- HttpOnly, SameSite=Strict cookies; Secure cookies and HSTS in production; exact HTTPS Origin validation.
- CSRF tokens on state-changing requests; request-size caps; CSP, nosniff and no-referrer headers.
- Fernet-encrypted provider credentials; write-only browser forms; secret redaction in errors and logs.
- Owner/project filters and composite foreign keys; cross-owner IDs return 404.
- Exact-hash, single-use external-write approvals bound to connection revision and expiry.
- Bounded document uploads (magic bytes, MIME, size, pages, pixels) and untrusted-document handling.
- Sandbox execution disabled until an isolated runner is configured; task code never runs in the API process.
- Dependency audits and secret scanning in the verification pipeline.

## Operator responsibilities
Use unique secrets, restrict database and provider access, enable backups, keep systems patched, review logs safely, restrict who can operate the deployment, and never place real credentials in the repository or model prompts.

## Reporting
Report vulnerabilities privately as described in `VULNERABILITY_DISCLOSURE_POLICY.md`. Do not test against accounts, data or infrastructure you do not own or have permission to test.
