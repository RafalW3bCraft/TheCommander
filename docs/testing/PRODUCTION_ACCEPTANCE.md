# Production Acceptance

**Status: NOT RUN / BLOCKED.**

No Render deployment, production domain cutover or live Patram GPU service was available in this environment. The following acceptance steps remain required after credentials/authorization are supplied:

1. Deploy `render.yaml` with owner-approved plans and secrets.
2. Run pre-deploy migration and verify `/health/ready` and `/health/worker`.
3. Attach the Render-generated `netzah.tech` DNS records without altering Zoho MX/SPF records.
4. Verify HTTPS, secure cookies, login, AI provider request, memory, projects, schedules, approvals, document upload and worker persistence.
5. Run a clean-browser production smoke test and record evidence.
