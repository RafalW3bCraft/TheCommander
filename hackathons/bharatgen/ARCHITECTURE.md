# Architecture

```
Browser ──► FastAPI /api/documents ──► PostgreSQL document_jobs + document_assets
                                              │
                                              ▼
                                   Document worker
                                     ├─ render PNG/JPEG/PDF pages
                                     ├─ call Patram adapter (full + focused reads)
                                     ├─ deterministic verification + policy
                                     └─ persist reads/checks/decision/review/events
                                              │
                                              ▼
                              Private Patram 1.5 GPU runtime
                              (vLLM or patram_runtime/server.py)
```

- Original document bytes and rendered pages are stored separately from raw reads, normalized values, automatic decisions and human corrections.
- Infrastructure failure marks the job `failed`; it is never converted into ABSTAIN.
- Document content never reaches the broker, tool executor, approval engine or external write path.
- Human review is bound to the exact decision ID; a second review of the same decision is rejected.
