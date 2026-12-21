# AI Architecture

## Assistant inference
- Provider adapters: Nebius (default NVIDIA model), OpenAI, Anthropic and Vultr with fixed HTTPS origins, bounded responses, no automatic fallback and encrypted credentials.
- Budgets: steps, context characters, output tokens, run duration, daily runs/tokens and optional verified-pricing spend caps. Unknown usage reserves the maximum allowance.
- Tool loop: model proposals are schema-validated, mode/skill-checked and executed only through the broker. GitHub writes require exact approval and receipt confirmation.

## Document Intelligence (Patram 1.5)
- `patram_vllm`: OpenAI-compatible image-before-text chat request to a private vLLM server.
- `patram_transformers`: bounded `/read` request to `patram_runtime/server.py` on an authorized GPU host.
- `test_double`: scripted fixture adapter used only outside production; always labelled and refused when `PRODUCTION=true`.
- Prompts are versioned in `commander/document_intelligence/prompts.py`. Document content is explicitly untrusted data.
- Verification uses Decimal/integer minor units, label filtering, arithmetic checks, full-vs-focused comparison, quality checks, duplicate detection and prompt-injection warnings.
- Policy is deterministic: ACCEPT only when a single final total agrees and all applicable checks pass; REVIEW for conflicts/uncertainty; ABSTAIN only when the target is absent, unreadable or not a bill.
- Evaluation compares A (raw single pass), B (focused re-read) and C (focused + verification + routing), reporting accuracy with coverage and incorrect-acceptance counts.

## VisionPsy (deferred)
- No competition-specific code is implemented before the published development window. The planned design uses local VisionPsy2-850M, screenshot-only evidence, dynamic coordinates, explicit stop conditions and an independent evaluator.
