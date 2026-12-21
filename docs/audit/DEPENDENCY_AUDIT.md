# Dependency Audit

## Frontend
- Lockfile: `frontend/package-lock.json`.
- Baseline `npm audit` reported 10 vulnerabilities (8 moderate, 2 critical: `cross-spawn`, `vite`).
- `npm --prefix frontend audit fix` updated the lockfile; `npm audit --audit-level=high` now reports **0 vulnerabilities**.
- Production build uses Vite 6.4.6 and TypeScript 5.9.3.

## Python
- Lockfile: `uv.lock`; Python `>=3.13,<3.14` for the main app.
- Added `python-multipart`, `pillow` and `pypdfium2` for bounded document uploads and page rendering.
- The separate `patram_runtime` project has its own dependencies (Torch/Transformers/Accelerate) and is not installed in the main API image.
- Upgraded locked `filelock` to 4.7.0 and `opentelemetry-api` to 1.46.2 after `pip-audit` reported advisories.
- Final local `pip-audit --local --skip-editable`: **No known vulnerabilities found**.

## Supply chain notes
- Main Docker images and Compose service images are digest-pinned.
- `patram_runtime/Dockerfile` uses a public PyTorch runtime image; pin its digest on the GPU host before production use.
- Never commit `.env`, `.env.runtime`, Hugging Face tokens or provider keys.
