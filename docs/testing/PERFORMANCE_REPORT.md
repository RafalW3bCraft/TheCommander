# Performance Report

## Frontend
- Production build after Document Intelligence: `frontend/dist/assets/index-*.js` ~315 kB (gzip ~97 kB) and CSS ~11.4 kB (gzip ~3.2 kB).
- Document upload is bounded to 10 MB and page rendering to 5 pages / 25 MP.

## Backend
- Baseline 223 collected tests completed in 689.62 s with PostgreSQL integration coverage.
- Owner locks are bounded; migrations use a longer dedicated timeout.
- Document jobs process one job per worker tick with lease recovery and bounded Patram calls.

## Not measured
- Real Patram GPU latency/VRAM (no GPU).
- Production Render latency, cold starts and database performance.
- Load testing against live providers.
