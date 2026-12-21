# Test Strategy

- **Backend unit tests**: normalization, arithmetic, verification policy, provider adapters, auth/session logic, project boundaries and document parsing.
- **PostgreSQL integration tests**: migrations, owner/project isolation, worker claims/recovery, approvals, schedules, notes, document jobs and review audit rules.
- **Browser tests**: Playwright against the real local FastAPI/PostgreSQL e2e server with controlled vendor transports; Chromium desktop, tablet and mobile viewports; Axe accessibility checks.
- **Evaluation tests**: deterministic 60-document synthetic suite and A/B/C metrics; test-double results are labelled and never presented as Patram accuracy.
- **Security checks**: secret scan, dependency audits, CSRF/origin/validation tests, upload validation and owner isolation.
- **Live gates**: gated Patram GPU test, live provider probes and production browser smoke tests require explicit credentials/infrastructure.
