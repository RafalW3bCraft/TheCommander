# Existing Work vs New BharatGen Work

## Pre-existing repository baseline
- Baseline commit: `66dad75e2d1d258945b6f6754cc14d4bd79ddddf` (2026-11-16).
- Existing TheCommander capabilities: FastAPI, React/Vite, PostgreSQL, auth, memory, projects, schedules, workers, connections, GitHub/Tavily tools, approvals, sandbox and Playwright tests.
- No Document Intelligence module existed at the baseline (`feature/patram-document-intelligence` initially pointed at the same commit).

## New work during the BharatGen period
Implemented on `feature/patram-document-intelligence` during the published 18–28 December 2026 period:
- `commander/migrations/014_document_intelligence.sql`
- `commander/document_intelligence/` (contracts, normalization, arithmetic, verification, policy, preprocessing, prompts, adapters, pipeline, service, routes, worker, synthetic suite, evaluation CLI)
- `patram_runtime/` separate GPU runtime project
- `frontend/src/DocumentsPage.tsx` and `frontend/e2e/documents.spec.ts`
- BharatGen documentation and fixture/evaluation artifacts.

## Product stabilization included on the feature branch
The feature branch also contains the earlier product-stabilization commit `18206d6` (lifecycle, context, accessibility, dependency fixes). Those are general product maintenance, not BharatGen-specific model/evaluation work.
