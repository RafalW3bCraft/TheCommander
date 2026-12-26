# AI Architecture

## Assistant inference
- Provider adapters: Nebius (default NVIDIA model), OpenAI, Anthropic and Vultr with fixed HTTPS origins, bounded responses, no automatic fallback and encrypted credentials.
- Budgets: steps, context characters, output tokens, run duration, daily runs/tokens and optional verified-pricing spend caps. Unknown usage reserves the maximum allowance.
- Tool loop: model proposals are schema-validated, mode/skill-checked and executed only through the broker. GitHub writes require exact approval and receipt confirmation.

## VisionPsy (deferred)
- No competition-specific code is implemented before the published development window. The planned design uses local VisionPsy2-850M, screenshot-only evidence, dynamic coordinates, explicit stop conditions and an independent evaluator.
