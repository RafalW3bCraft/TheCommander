# Production Architecture

```
Browser
  │ HTTPS / same-origin
  ▼
Render web service (FastAPI + built React)
  ├── PostgreSQL (Render database; all authoritative records + optional notes)
  └── Run worker (schedules, runs, approvals, memory sync)
```

- Sandbox execution is disabled on Render; use a separately authorized isolated execution service if needed.
- Provider credentials are stored encrypted in PostgreSQL; Render secrets hold only infrastructure keys.
