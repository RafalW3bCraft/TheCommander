# Subprocessors and Providers

**Last updated:** 2026-12-21

The operator must list the actual providers enabled in its deployment.

| Provider | Purpose | Data sent | Notes |
|---|---|---|---|
| Nebius Token Factory | Default inference | Selected prompts, context, memory and tool results | NVIDIA model; provider terms apply |
| OpenAI / Anthropic / Vultr | Optional inference | Same as above when explicitly selected | No automatic fallback |
| Tavily | Research search | Query and approved domains | Search results persisted as evidence |
| GitHub | Repository reads and approved issue writes | Repository metadata/issues; approved issue content | Writes require exact approval |
| Hugging Face / Patram GPU runtime | Document reading | Uploaded/rendered document images and versioned prompt | Private GPU runtime; gated model access |
| PostgreSQL host (e.g. Render) | Storage | Application records, encrypted credentials, optional notes/documents | Operator must configure backups/TLS |
| Vultr sandbox (optional) | Code/browser tasks | Goal, bounded output, screenshots | Disabled unless configured |
| Optional Mem0/pgvector index | Derived memory search | Bounded memory prefix and local embedding | Private service; own backup policy |

Provider trademarks identify integrations and do not imply endorsement. Review each provider's current terms and data-processing agreement before commercial use.
