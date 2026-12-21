# Business Readiness Assessment

**Prepared:** 2026-12-21  
**Project:** TheCommander — Copyright © 2024–2026 RafalW3bCraft · Built by RafalW3bCraft  
**Overall status:** **NOT YET READY FOR PUBLIC OR COMMERCIAL LAUNCH.** Local engineering verification is complete; deployment, live model inference, legal review, operational approvals and commercial controls remain open.

This assessment separates what is verified from what is merely implemented or planned. It does not treat a build, a test double or a local smoke test as production readiness.

## 1. Readiness by business domain

| Domain | Status | Verified evidence | Open requirements |
|---|---|---|---|
| Core product (auth, chat, memory, projects, schedules, approvals, notes) | **Ready locally** | 243 backend tests, Chromium + Firefox journeys (14/14 each), onboarding 2/2, coverage 87.07%, production-image browser smoke | Production browser acceptance after deploy |
| Document Intelligence (BharatGen) | **Partial** | Upload, verification, review, export and evaluation harness verified with labelled test double | Real Patram 1.5 GPU inference, live stress-test results, CORD v2 run |
| Visual Operator (VisionPsy) | **Blocked by event timing** | Architecture and five-case plan only | Implement and evaluate 11–17 Jan 2027 |
| Security controls | **Partial** | Argon2, sessions, CSRF/Origin, encryption, approvals, rate limits, secret scan, dependency audits, production-mode HTTPS browser smoke (HSTS/CSP/Secure cookies) | Independent penetration test, production secret review, sandbox gVisor verification |
| Privacy and legal | **Draft only** | Policy suite in `docs/policies/` | Operator identity/contact, jurisdiction review, DPA/subprocessor review, legal sign-off |
| Accessibility | **Partial** | Automated Axe checks pass in Chromium/Firefox; responsive layouts; reduced motion | Manual screen-reader audit, WebKit verification, full zoom/orientation matrix |
| Deployment and operations | **Blocked** | `render.yaml`, Docker smoke, health endpoints, backup/rollback runbooks | Render account, owner-approved paid plans, DNS access, production restore drill |
| Reliability and performance | **Partial** | Local functional tests, bounded jobs, lease recovery, Docker smoke | Load/soak testing, monitoring activation, incident drill |
| Support | **Not started** | GitHub issue tracker only | Support contact, response expectations, escalation path |
| Commercial (billing, plans, sales) | **Not started** | None | Pricing validation, billing provider, terms of sale, refund/cancellation policy |
| Competitive positioning | **Documented** | `docs/business/COMPETITIVE_ANALYSIS.md` | Validate target segment and willingness to pay |

## 2. What is verified today

- Owner bootstrap, login/logout, invitations, private accounts, session revocation and reauthentication.
- Assistant conversations, project isolation, persistent memory CRUD/export/recall, notes, schedules and background worker execution.
- Research and GitHub workflows with exact, single-use, hash-bound approvals and uncertain-write reconciliation (fixture-provider browser tests; live provider calls require current credentials).
- Document Intelligence workflow with the clearly labelled `test_double` adapter: upload, ACCEPT/REVIEW/ABSTAIN routing, human correction, audit trail and evidence export.
- Deterministic 60-document Indian stress suite and A/B/C evaluation harness; harness verified, **not** a Patram accuracy result.
- Production Docker smoke: image build, `$PORT`, health endpoints, run worker, document worker, upload and PostgreSQL notes.
- Dependency audits (`npm audit` 0 vulnerabilities; `pip-audit` clean), Ruff/format/mypy, secret scan.
- Chromium and Firefox browser suites including accessibility checks.
- In-app Policies workspace (pre-login and authenticated) and visible attribution.

## 3. Hard blockers before launch

| # | Blocker | Why it blocks launch | Required owner action |
|---|---|---|---|
| B1 | No production deployment | No public URL or uptime | Provide Render access and approve paid service/database/worker plans |
| B2 | Domain not configured | `netzah.tech` does not serve the app | Approve DNS changes; preserve existing Zoho MX/SPF/verification records; add Render-generated records |
| B3 | Live Patram inference not run | Document Intelligence accuracy is unmeasured | Authorized NVIDIA GPU (~20 GB+ VRAM) and accepted Hugging Face access to `bharatgenai/Patram1.5-7B` |
| B4 | CORD v2 not evaluated | No public benchmark comparison | Approve dataset download under CC-BY-4.0 terms and a run window |
| B5 | Live provider credentials absent | Real AI/research/GitHub calls unverified in this session | Provide Nebius/Tavily/GitHub keys through the secure connection flow |
| B6 | Policies not legally reviewed | Public/commercial terms are drafts | Name the legal operator, contact address, hosting region; qualified legal review |
| B7 | No independent security test | Enterprise buyers expect assurance | Commission penetration test; decide whether SOC 2/ISO 27001 is required |
| B8 | Support process absent | Users need a contact and escalation path | Publish support address and response expectations |
| B9 | No billing/commercial terms | Cannot charge customers | Decide model, billing provider, refund/cancellation terms |
| B10 | VisionPsy window | Computer-use capability is not built | Revisit 11–17 January 2027 |

## 4. Launch checklist

### Pre-launch (engineering)

- [ ] Deploy to Render staging with approved plans and run `docs/testing/PRODUCTION_ACCEPTANCE.md`.
- [ ] Run real Patram 1.5 inference and the synthetic 60-document evaluation; publish honest metrics.
- [ ] Run CORD v2 evaluation if licensing and time permit.
- [ ] Run live Nebius/Tavily/GitHub smoke and one authorized disposable GitHub issue write with read-back.
- [ ] Verify production worker executes a schedule after the browser closes.
- [ ] Perform a backup and restore drill into an isolated database.
- [ ] Confirm `DATABASE_NOTES=true`, persistent storage and document persistence across redeploy.
- [ ] Verify HTTPS, cookies, CORS/Origin, CSP and HSTS on the production domain.
- [ ] Run Chromium + Firefox production browser journeys; record WebKit limitation if unresolved.
- [ ] Complete a manual accessibility pass (keyboard, screen reader, 200% zoom, mobile).

### Pre-launch (business and legal)

- [ ] Publish operator identity, contact address and hosting region.
- [ ] Obtain legal review of `docs/policies/` for the operating jurisdiction.
- [ ] Publish subprocessor list matching the providers actually enabled.
- [ ] Confirm retention settings and deletion response process.
- [ ] Prepare incident response contacts and disclosure channel.
- [ ] Decide support hours and response targets.
- [ ] If charging: publish pricing, billing terms, refund/cancellation policy and tax handling.
- [ ] Confirm third-party model/provider terms permit the intended commercial use.

### Launch

- [ ] Announce only after all P0/P1 items above are closed or explicitly accepted as limitations.
- [ ] Monitor health endpoints, worker heartbeats, failed jobs and error logs.
- [ ] Keep the previous verified image/commit and matching database backup for rollback.
- [ ] Confirm rollback procedure and DNS rollback record.

### Post-launch

- [ ] Weekly dependency and secret scans.
- [ ] Monthly restore test and access review.
- [ ] Track failed jobs, abstention/review rates and user-reported errors.
- [ ] Review provider usage and cost against budget.

## 5. Decisions requiring explicit owner authorization

1. Provisioning paid Render services or increasing plans.
2. Changing DNS for `netzah.tech` or any subdomain.
3. Provisioning GPU infrastructure or incurring model inference charges.
4. Publishing policies, videos, posts or hackathon submissions.
5. Sending external communications (organizers, providers, customers).
6. Deleting or migrating production data.
7. Granting third-party access to the repository or credentials.

## 6. Status statement

TheCommander is suitable for **local evaluation and controlled demonstrations** today. It should not be marketed as a production or commercial service until B1–B9 are resolved, the live Patram results are published, and the production acceptance report is completed with evidence.

See also: `docs/audit/KNOWN_LIMITATIONS.md`, `docs/business/COMPETITIVE_ANALYSIS.md`, `docs/policies/README.md`, `docs/deployment/`, `docs/testing/PRODUCTION_ACCEPTANCE.md`.
