# Privacy Policy

**Last updated:** 2026-12-26  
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

## Before you upload
A bill can contain someone else's personal details. Use public or synthetic receipts for the demo. The document worker sends a rendered page and a focused crop to the configured model service. A reviewer with authorized access may see the original, its extracted text and the correction history. A correction preserves the earlier decision for audit. Avoid including personal information in review notes or exported files.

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

## Requests and complaints
Use the deployment operator’s private channel to request access, correction, deletion, consent withdrawal where relevant, or review of an automated decision. Describe the affected account and project without attaching a bill. The operator may need to verify identity before releasing data. Withdrawal may disable a dependent feature. Copies already exported or shared may need a separate request to their recipients.

Before public launch, the operator must publish its identity, private contact and complaint process, hosting locations, active processors, retention periods and backup expiry. This draft cannot confirm those deployment choices.

## Contact
Use the contact address published by the deployment operator. For the open-source project, open an issue at https://github.com/RafalW3bCraft/TheCommander without including secrets or private data.
