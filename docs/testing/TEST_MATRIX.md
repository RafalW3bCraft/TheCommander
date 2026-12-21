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
| Cross-browser | Playwright | Chromium + Firefox | 13/13 each; WebKit blocked by host libs |
| Docker image smoke | manual multi-container | Docker + PostgreSQL | Passed |
| VisionPsy | deferred | Authorized local runtime + event window | Blocked by timing |
| Policies and attribution | Playwright + Axe | Chromium (Firefox via cross-browser suite) | Passed; pre-login and authenticated policy navigation, table rendering, mobile reflow |
