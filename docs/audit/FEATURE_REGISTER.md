# Feature Register

| Feature ID | Feature | User goal | UI entry | Backend | Data/AI dependencies | Current status | Evidence | Remaining work |
|---|---|---|---|---|---|---|---|---|
| F-001 | Owner auth | Securely access private workspace | Login/Bootstrap | `auth.py`, `api.py` | PostgreSQL sessions | BROWSER_VERIFIED | `accounts.spec.ts`, `bootstrap.spec.ts` | Live production smoke |
| F-002 | Assistant conversations | Ask, plan, research and automate | Assistant | `engine.py`, `runs.py` | Provider, memory, projects | BROWSER_VERIFIED (fixture provider) | `workflows.spec.ts` | Live provider credentials |
| F-003 | Persistent memory | Retain/control preferences | Memory | `memory.py` | PostgreSQL | BROWSER_VERIFIED | `workflows.spec.ts` | None local |
| F-004 | Projects | Isolate, rename and safely delete work | Project selector | `projects.py` | PostgreSQL composite FKs | BROWSER_VERIFIED | `z-upgrade.spec.ts`, `projects.spec.ts` | None local |
| F-005 | Skills/research/GitHub approval | Produce cited work and exact writes | Skills/Activity | `broker.py`, `engine.py` | Provider, GitHub, Tavily | BROWSER_VERIFIED (fixture provider) | `workflows.spec.ts` | Live authorized write test |
| F-006 | Schedules/worker | Run tasks after browser closes | Assistant/Skills | `schedules.py`, `worker.py` | PostgreSQL worker | BROWSER_VERIFIED | `workflows.spec.ts` | Production worker soak |
| F-007 | Connections/settings | Configure providers safely | Settings | `connections.py`, `preferences.py` | Encrypted secrets | BROWSER_VERIFIED (fixture provider) | `workflows.spec.ts` | Live provider keys |
| F-008 | Sandbox | Isolated code/browser tasks | Sandbox | `commander/sandbox/` | Vultr, containers | INTEGRATION_VERIFIED (fixtures) | `test_sandbox_*` | Real gVisor execution |
| F-009 | Notes | Durable workspace files | Settings/Assistant | `notes.py` | Filesystem or PostgreSQL | INTEGRATION_VERIFIED / DOCKER_VERIFIED | `test_hardening.py`, `docker-smoke.txt` | None |
| F-010 | Document upload/worker | Read bills with Patram | Documents | `commander/document_intelligence/` | PostgreSQL, Patram | BROWSER_VERIFIED (test double) | `documents.spec.ts` | Real Patram GPU |
| F-011 | Verification/decision | ACCEPT/REVIEW/ABSTAIN final total | Documents | normalization/arithmetic/verification/policy | Decimal, checks | INTEGRATION_VERIFIED | `test_document_intelligence.py` | Live model evaluation |
| F-012 | Human review | Correct/reject with audit trail | Documents | service/routes | PostgreSQL | BROWSER_VERIFIED | `documents.spec.ts` | None |
| F-013 | Evaluation harness | Compare A/B/C reproducibly | CLI | `evaluate.py`, `synthetic.py` | Test double/live adapter | INTEGRATION_VERIFIED (test double) | `test_document_evaluation.py` | Live Patram + CORD |
| F-014 | VisionPsy visual operator | Screenshot-only computer use | Planned | Deferred | Local VisionPsy2 | BLOCKED (event timing) | `hackathons/visionpsy/` | Implement 11–17 Jan 2027 |
| F-015 | Render deployment | Host production | Render | `render.yaml`, Docker | Render/PostgreSQL | BLOCKED (no credentials) | `docs/deployment/` | Deploy with owner approval |
| F-016 | Policies and attribution | Read privacy/terms/policies in-app; see copyright and builder credit | Login/Policies | `frontend/src/PoliciesPage.tsx`, `policies.generated.ts` | Bundled `docs/policies/*.md` | BROWSER_VERIFIED | `policies.spec.ts` | Legal review and operator identity |
| F-017 | Competitive and business analysis | Understand market position and launch blockers | Docs | `docs/business/` | Official web/GitHub/HF sources | DOCUMENTED | `COMPETITIVE_ANALYSIS.md`, `BUSINESS_READINESS.md` | Owner validation of pricing/segment |
| F-018 | First-time onboarding | Create owner, configure provider, run task, reload and re-login | Bootstrap/Login | `api.py`, `main.tsx` | PostgreSQL, fixture provider | BROWSER_VERIFIED (Chromium + Firefox) | `bootstrap.spec.ts` | Live provider credentials |
