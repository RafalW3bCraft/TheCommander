# TheCommander — Project Overview

TheCommander is an owner-controlled personal AI engineering assistant. It combines a React/TypeScript interface, a FastAPI API, PostgreSQL persistence, durable background workers, persistent memory, scoped tools, exact human approvals, research, scheduling, notes, and a gated sandbox workspace.

The repository preserves its MIT license, Git history, prior hackathon work, and the full project-local ECC catalog under `.agents/`. The supported runtime is FastAPI + React + PostgreSQL + separate workers; the obsolete Flask runtime remains retired in Git history.

## Current product capabilities

- Owner bootstrap, login, logout, invitations, private accounts, session revocation and reauthentication.
- Assistant conversations with Ask, Plan, Research and Automate modes; Build/Review fail closed until isolated coding execution is configured.
- Persistent explicit/inferred memory, project scope, search, export, correction and deletion.
- Project-scoped conversations, runs, schedules and memory.
- Skills: Engineering briefing, Research to action and Follow-through.
- Exact GitHub issue proposals with hash-bound approval, single-use execution, receipt verification and uncertain-write reconciliation.
- Durable schedules and background execution independent of an open browser.
- Sandbox workspace (code and browser) with containment boundaries, approvals and evidence, disabled until explicitly configured.
- Provider connections for Nebius, OpenAI, Anthropic, Vultr, GitHub, Tavily and workspace notes; credentials are encrypted at rest.
- Optional PostgreSQL-backed notes for multi-service deployments.
- **BharatGen Track 3 Document Intelligence**: bounded PNG/JPEG/PDF upload, Patram 1.5 HTTP adapters, structured extraction, deterministic verification, ACCEPT/REVIEW/ABSTAIN routing, human review and reproducible evaluation harness.
- **VisionPsy Track 2 Visual Operator**: competition-specific implementation is intentionally deferred until the published 11–17 January 2027 development window.

## Verified status

Local backend and Chromium browser verification are available in this workspace. Live Nebius/Tavily/GitHub acceptance is historical and requires current credentials. Real Patram GPU inference, CORD v2 evaluation, Render deployment, `netzah.tech` cutover and VisionPsy evaluation are not claimed as complete. See `docs/audit/KNOWN_LIMITATIONS.md`.
