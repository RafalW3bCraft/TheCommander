# Security Review

## Controls reviewed
- Argon2 password hashing; opaque hashed server-side sessions; HttpOnly/SameSite/secure production cookies.
- CSRF header validation, exact Origin validation, request-size caps, CSP, nosniff, no-referrer and HSTS in production.
- Owner filters and composite foreign keys across projects, runs, actions, sandbox and document records.
- Fernet-encrypted provider credentials; secrets never returned to the browser or model context.
- Exact-hash GitHub approval, connection-revision binding, single-use execution, receipt confirmation and read-only uncertain-write reconciliation.
- Document uploads validate magic bytes, MIME, size and page limits; document text is untrusted and never reaches the broker or tool executor.
- Patram runtime is private, bounded and separate from the application API; production refuses the test double.
- Render blueprint keeps `SANDBOX_ENABLED=false`, uses secret env vars and preserves existing DNS email records.

## Findings fixed in this pass
- Owner-lock wait no longer fails at 15 seconds during slow provider calls.
- Cancel/disable/revoke no longer hide an executing external write; the run/action remains `uncertain` for reconciliation.
- Mixed-case GitHub repository confirmation no longer creates permanently uncertain writes.
- Project deletion returns 409 for retained records instead of 503.
- Quoted citations and uppercase domains are handled without weakening allowlists.
- Frontend voice buttons have correct accessible names and unique IDs.

## Remaining limitations
- No independent penetration test was performed.
- Real gVisor/container sandbox containment was not executed in this environment.
- Live provider credentials and Render/DNS access were unavailable.
- Document Intelligence live Patram inference requires an authorized GPU host and accepted Hugging Face access.
