# AI Disclosure

**Last updated:** 2026-12-21

TheCommander uses third-party and open-weight AI models. Outputs are probabilistic and may be wrong, incomplete, biased or based on stale information. The application does not claim that model output is verified truth.

## Document Intelligence
- Patram 1.5 performs document reading through the configured adapter. The application records raw responses, normalized values, deterministic checks and an ACCEPT/REVIEW/ABSTAIN decision.
- ACCEPT means the configured checks passed; it is not a legal or financial guarantee.
- REVIEW means a human should confirm the value. ABSTAIN means no usable answer could be established.
- No arbitrary confidence percentage is used. Human corrections are stored separately from automatic model accuracy.
- The labelled `test_double` adapter is for tests only and is refused in production.

## External actions
AI-generated tool requests cannot grant themselves permissions. External writes require exact human approval and independent receipt confirmation. Uncertain writes are reconciled read-only and are never blindly retried.

## Human oversight
Users remain responsible for reviewing outputs, checking cited sources, protecting sensitive data and deciding whether an action is appropriate.
