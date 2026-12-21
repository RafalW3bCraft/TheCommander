# Privacy Policy

**Last updated:** 2026-12-21  
**Operator:** the deployment owner identified on the public site  
**Project owner / builder:** RafalW3bCraft

## Scope
This policy describes how TheCommander processes account, workspace, conversation, memory, file, integration and document-intelligence data. A self-hosted owner controls the database and may set additional policies.

## Data we process
- Account data: username, display name, password hash, role, session records, CSRF/session metadata, invitations and audit events.
- Workspace data: projects, conversations, messages, memory entries, notes, schedules, runs, approvals, receipts, activity events and usage records.
- Integration data: encrypted provider credentials, repository/domain scopes and provider validation metadata.
- Document data: uploaded original documents, rendered pages, raw Patram responses, extracted fields, verification checks, decisions, human reviews and audit events.
- Technical data: request metadata, rate-limit counters, health/heartbeat records and diagnostic logs that omit secrets, prompts and provider bodies.

## Purposes
Provide the service, execute requested tasks, enforce owner/project isolation, maintain approvals and audit trails, protect the service, diagnose failures, enforce budgets and meet legal obligations.

## Legal bases (where applicable)
Contract/requested service; legitimate interests in security and reliability; consent where required; and legal obligations. The operator must confirm the applicable bases for its jurisdiction.

## Sharing and subprocessors
Selected context may be sent to the inference provider chosen by the owner (for example Nebius, OpenAI, Anthropic or Vultr). Research queries go to Tavily; approved issue content goes to GitHub; document images go to the configured Patram runtime. See `SUBPROCESSORS_AND_PROVIDERS.md`. Credentials are encrypted at rest and are not returned to the browser.

## Retention
Active records remain until deleted by the owner or the operator's retention policy. Deleted conversations remove active message history; run results, notes, provider copies, backups and audit records may persist as described in `DATA_RETENTION_AND_DELETION.md`.

## Security
Argon2 password hashing, opaque server-side sessions, HttpOnly/SameSite cookies, CSRF and Origin checks, encrypted provider credentials, owner/project filters, bounded uploads and exact approvals. No system is perfectly secure; see `SECURITY_POLICY.md`.

## Your choices
Owners can correct/delete memory, delete conversations and notes, revoke sessions and connections, export memory, and request deletion of deployment data from the operator. Some records may be retained for security, legal or backup reasons.

## Contact
Use the contact address published by the deployment operator. For the open-source project, open an issue at https://github.com/RafalW3bCraft/TheCommander without including secrets or private data.
