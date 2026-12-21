# Rollback

- Migrations are forward-only and additive; there is no automatic destructive down-migration.
- Before promotion, record the deployed commit and image digest.
- To roll back, redeploy the previous verified commit/image, then restore the matching pre-upgrade database backup only if schema compatibility requires it.
- Never restore over the only live database copy; test restoration in an isolated database first.
- Keep old volumes and DNS records until acceptance is complete.
