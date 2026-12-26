# Render Setup

## Blueprint
`render.yaml` defines:
- `thecommander-web`: Docker web service, `/health/ready`, pre-deploy migration.
- `thecommander-worker`: always-on run/schedule worker.
- `thecommander-document-worker`: document processing worker.
- `thecommander-db`: PostgreSQL database.

The web and worker services set `DATABASE_NOTES=true` so notes are shared through PostgreSQL instead of a disk that cannot be attached to both services. `SANDBOX_ENABLED=false` because Render cannot provide the gVisor sandbox runner. Document Intelligence is disabled by default until an authorized private Patram runtime is configured.

## Plans and cost authorization
The blueprint uses template plans (`starter` services, `free` database) and is **not deployed**. A production deployment requires the owner to approve paid always-on service and database plans; Render free databases are not suitable for durable production data. Do not deploy this blueprint until that authorization is explicit.

## Deployment steps (after authorization)
1. Create a Render Blueprint from the repository.
2. Set secret values in Render (never commit them): `ENCRYPTION_KEY`, `BOOTSTRAP_TOKEN`.
3. Supply an approved PostgreSQL plan/region; keep all services in the same region.
4. Confirm `APP_ORIGIN=https://netzah.tech`, `PRODUCTION=true`, `DATABASE_NOTES=true`.
5. Deploy and verify `python -m commander.cli migrate` completed.
6. Check `/health/live`, `/health/ready` and `/health/worker`.
7. Keep document processing disabled until the GPU smoke test passes. Set the same private HTTPS `PATRAM_BASE_URL`, `PATRAM_MODEL`, 40-character `PATRAM_MODEL_REVISION` and `DOCUMENT_ADAPTER` on both the web service and the document worker. The blueprint only prompts for the endpoint on the document worker. For the web service add the endpoint and revision explicitly. For `patram_transformers`, set the shared `PATRAM_API_KEY` only on the document worker and the private GPU runtime. The web service does not need that secret. For `patram_vllm`, check the served revision separately. Enable `DOCUMENT_INTELLIGENCE_ENABLED=true` on the document worker first, then the web service. Keep the general run worker disabled for documents. Preserve these changes when syncing the blueprint.
8. Run the production browser acceptance checklist in `docs/testing/PRODUCTION_ACCEPTANCE.md`.

## Health endpoints
- `/health/live`: process liveness.
- `/health/ready`: database and optional sandbox-runner readiness.
- `/health/worker`: run-worker heartbeat freshness (503 when offline).
