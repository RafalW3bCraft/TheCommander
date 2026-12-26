# Environment Variables

| Variable | Required | Purpose |
|---|---|---|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `DATABASE_SCHEMA` | No | Schema name (default `commander`) |
| `ENCRYPTION_KEY` | Yes | Fernet key for provider credentials; back up separately |
| `BOOTSTRAP_TOKEN` | Yes | One-time owner bootstrap token (32+ chars) |
| `APP_ORIGIN` | Production yes | Exact HTTPS origin, e.g. `https://netzah.tech` |
| `PRODUCTION` | Production yes | Enables secure cookies/HSTS and strict origin validation |
| `DATABASE_NOTES` | Render yes | Store notes in PostgreSQL instead of local disk |
| `WORKSPACE_ROOT` | Local only | Filesystem note path when `DATABASE_NOTES=false` |
| `SANDBOX_ENABLED` | No | Keep `false` on Render |
| `API_RATE_LIMIT_PER_MINUTE` | No | Per-owner API limit; default 300, e2e server uses 5000 |
| `NEBIUS_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `VULTR_API_KEY`, `GITHUB_TOKEN`, `TAVILY_API_KEY` | Optional | Imported into encrypted connections via Settings |
| `MEMORY_INDEX_URL`, `MEMORY_INDEX_TOKEN` | Optional | Private Mem0/pgvector index service |

Never commit populated `.env` or `.env.runtime` files.
