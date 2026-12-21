# Test Matrix

| Area | Automated coverage | Environment | Current status |
|---|---|---|---|
| Auth/accounts/sessions | pytest + Playwright | PostgreSQL + Chromium | Verified locally |
| Memory/projects | pytest + Playwright | PostgreSQL + Chromium | Verified locally |
| Assistant/runs/approvals | pytest + Playwright | Fixture provider + PostgreSQL | Verified locally |
| Schedules/worker | pytest + Playwright | Separate worker + PostgreSQL | Verified locally |
| Settings/connections | pytest + Playwright | Fixture provider | Verified locally |
| Sandbox policy/records | pytest + offline UI Playwright | Fixtures; no real gVisor | Verified with fixtures |
| Document upload/worker/review | pytest + Playwright | PostgreSQL + Chromium + test double | Verified locally |
| Patram HTTP adapter | pytest with MockTransport | Unit | Verified contract only |
| Real Patram 1.5 | gated pytest | Authorized GPU host | Blocked |
| Evaluation harness | pytest + CLI | Test double | Verified harness only |
| CORD v2 | loader/CLI | External dataset | Blocked |
| Render deployment | blueprint/runbooks | Render account | Blocked |
| Cross-browser | Playwright | Chromium + Firefox | 15/15 each + onboarding 2/2; WebKit blocked by host libs |
| Docker image smoke | manual multi-container + browser | Docker + PostgreSQL + Chromium | Passed; API/worker/upload/notes + 11-page browser journey |
| VisionPsy | deferred | Authorized local runtime + event window | Blocked by timing |
| Policies and attribution | Playwright + Axe | Chromium + Firefox | Passed; pre-login/authenticated navigation, table rendering, attribution, Axe, 320–1920 px reflow |

| First-time onboarding | Playwright bootstrap suite | Fresh schema + Chromium/Firefox | Passed 2/2; bootstrap, provider setup, AI request, persistence |
| Production-mode HTTPS | Playwright + local TLS | PRODUCTION=true + self-signed cert | Passed; headers, Secure cookies, bootstrap, persistence |
| Backup/restore drill | backup_smoke | Isolated temp DBs + Docker pg_dump/pg_restore | Passed; memory, settings, encrypted connection, migrations, notes archive |
| Packaged release clean Compose | verify_package | Docker Compose v2 | Blocked on this host (no Compose plugin); manifest/archive verified, image smoke passed |
| Project deletion | Playwright + API | PostgreSQL + Chromium/Firefox | Passed; blocked with retained memory, succeeds for empty project, hidden for default |
