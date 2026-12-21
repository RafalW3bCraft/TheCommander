# TheCommander Policy Suite

**Status:** operational drafts for owner and qualified legal review. They are not legal advice and must be reviewed against the operator's jurisdiction, contracts, provider terms and deployment model before public or commercial use.

TheCommander is primarily an owner-controlled, self-hosted application. A public deployment must identify its legal operator, contact address, hosting region, subprocessors and retention settings.

- [Privacy Policy](PRIVACY_POLICY.md)
- [Terms of Service](TERMS_OF_SERVICE.md)
- [Acceptable Use Policy](ACCEPTABLE_USE_POLICY.md)
- [AI Disclosure](AI_DISCLOSURE.md)
- [Security Policy](SECURITY_POLICY.md)
- [Data Retention and Deletion](DATA_RETENTION_AND_DELETION.md)
- [Subprocessors and Providers](SUBPROCESSORS_AND_PROVIDERS.md)
- [Cookie Policy](COOKIE_POLICY.md)
- [Accessibility Statement](ACCESSIBILITY_STATEMENT.md)
- [Open Source and Attribution](OPEN_SOURCE_AND_ATTRIBUTION.md)
- [Incident Response Policy](INCIDENT_RESPONSE_POLICY.md)
- [Vulnerability Disclosure Policy](VULNERABILITY_DISCLOSURE_POLICY.md)
- [Business Continuity and Backup Policy](BUSINESS_CONTINUITY_AND_BACKUP_POLICY.md)

Copyright (c) 2024–2026 RafalW3bCraft. Built by RafalW3bCraft.

## Editing policies

Policy markdown in this directory is bundled into the frontend by
`frontend/scripts/generate-policies.mjs`. After editing any policy, run:

```sh
npm --prefix frontend run policies:generate
```

The generated file `frontend/src/policies.generated.ts` is committed so the
production image (which copies only `frontend/dist`) serves the same text.
