# Render Setup

## Blueprint
`render.yaml` defines:
- `thecommander-web`: Docker web service, `/health/ready`, pre-deploy migration.
- `thecommander-worker`: always-on run/schedule worker.
- `thecommander-db`: PostgreSQL database.

The web and worker services set `DATABASE_NOTES=true` so notes are shared through PostgreSQL instead of a disk that cannot be attached to both services. `SANDBOX_ENABLED=false` because Render cannot provide the gVisor sandbox runner.

## Plans and cost authorization
The blueprint uses template plans (`starter` services, `free` database) and is **not deployed**. A production deployment requires the owner to approve paid always-on service and database plans; Render free databases are not suitable for durable production data. Do not deploy this blueprint until that authorization is explicit.

## Deployment steps (after authorization)
1. Create a Render Blueprint from the repository.
2. Set secret values in Render (never commit them): `ENCRYPTION_KEY`, `BOOTSTRAP_TOKEN`.
3. Supply an approved PostgreSQL plan/region; keep all services in the same region.
4. Confirm `APP_ORIGIN=https://netzah.tech`, `PRODUCTION=true`, `DATABASE_NOTES=true`.
5. Deploy and verify `python -m commander.cli migrate` completed.
6. Check `/health/live`, `/health/ready` and `/health/worker`.
7. Run the production browser acceptance checklist in `docs/testing/PRODUCTION_ACCEPTANCE.md`.

## Health endpoints
- `/health/live`: process liveness.
- `/health/ready`: database and optional sandbox-runner readiness.
- `/health/worker`: run-worker heartbeat freshness (503 when offline).

## Temporary free deployment

Choose `render.free.yaml` explicitly in the Render Blueprint form. Review the
plan before applying it. It should list only one free Docker web service and
one free PostgreSQL database in Singapore. Use a workspace with an unused free
database slot. External database access is disabled.

The web service supervises the API and worker in a single container. Both use
the same database and migration lock. The service can sleep, delaying scheduled
work until it wakes. The free database expires after 30 days. Use synthetic
data only. Export any needed records before expiry.

Render generates `ENCRYPTION_KEY` and `BOOTSTRAP_TOKEN` at creation. Keep
both private. Retrieve the bootstrap token from the web service's Environment
page to create the first owner. Do not regenerate the encryption key when
redeploying. The default origin is the service's Render HTTPS URL. If a custom
domain is verified later, set `APP_ORIGIN` to its exact HTTPS origin and
redeploy. Check `/health/ready` and `/health/worker` after deployment.
