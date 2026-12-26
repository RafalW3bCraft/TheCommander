# Test Strategy

- **Backend unit tests**: provider adapters, auth/session logic, and project boundaries.
- **PostgreSQL integration tests**: migrations, owner/project isolation, worker claims/recovery, approvals, schedules and notes.
- **Browser tests**: Playwright against the real local FastAPI/PostgreSQL e2e server with controlled vendor transports; Chromium desktop, tablet and mobile viewports; Axe accessibility checks.
- **Security checks**: secret scan, dependency audits, CSRF/origin/validation tests and owner isolation.
- **Live gates**: live provider probes and production browser smoke tests require explicit credentials/infrastructure.
