# Production Architecture

```
Browser
  │ HTTPS / same-origin
  ▼
Render web service (FastAPI + built React)
  ├── PostgreSQL (Render database; all authoritative records + optional notes)
  ├── Run worker (schedules, runs, approvals, memory sync)
  └── Document worker
        └── private HTTP ──► Patram 1.5 GPU runtime (authorized GPU host)
```

- Render web/worker instances do not load Patram weights or Torch.
- Sandbox execution is disabled on Render; use a separately authorized isolated execution service if needed.
- Provider credentials are stored encrypted in PostgreSQL; Render secrets hold only infrastructure keys.
- Optional object storage is not yet configured; document assets are bounded in PostgreSQL.
