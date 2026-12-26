# Known Limitations and Blockers

## Verified locally
- Backend unit/integration tests, PostgreSQL migrations, worker logic, frontend build/lint, Chromium/Firefox browser journeys and first-time onboarding.
- Production-mode HTTPS configuration locally with a self-signed certificate (HSTS, CSP, Secure cookies, persistence).

## Implemented but not live-verified
- Render deployment: `render.yaml` and runbooks exist, but no Render credentials/authorization were available.
- `netzah.tech` cutover: DNS was inspected (no A/AAAA; existing Zoho MX/SPF records preserved), but no DNS/Render changes were made.
- Live Nebius/Tavily/GitHub provider calls: historical evidence exists, current credentials were not present.
- Cross-browser (Firefox/WebKit) and full viewport matrix: only Chromium was run.
- Real gVisor sandbox execution: not run.
- Packaged-release clean Compose smoke (`scripts/verify_package.py`): blocked on this host because the Docker Compose plugin is not installed; the production Docker image itself was built and browser-verified directly. Re-run on a host with Docker Compose v2.

## Deferred by event timing
- VisionPsy Track 2 implementation and five-case evaluation: official development period is 11–17 January 2027. No competition-specific code was written before that window.

## Product limitations
- Conversation result text can remain in run records after a conversation is deleted; privacy copy now states this accurately.
- The Render blueprint uses free database/starter service plans as templates; production requires owner-approved paid plans and a backup policy.
- Policies in `docs/policies/` are operational drafts requiring operator identity/contact and qualified legal review before public or commercial use.
- No billing, subscription, team sharing, SSO/SAML, support SLA or enterprise certifications exist yet; see `docs/business/BUSINESS_READINESS.md`.
