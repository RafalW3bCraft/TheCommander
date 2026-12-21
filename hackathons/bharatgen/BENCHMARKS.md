# Baseline Configurations and Metrics

All configurations use the same model revision, prompts, preprocessing and inputs.

| Configuration | Behavior |
|---|---|
| **A — Raw single pass** | One full-page Patram read; naive ACCEPT if a non-null amount is parsed, ABSTAIN if not found, REVIEW on parse error. |
| **B — Focused re-read** | Full-page read plus focused crop re-read; ACCEPT only when both normalize to the same amount/currency. |
| **C — TheCommander verified** | Focused re-read + deterministic checks + ACCEPT/REVIEW/ABSTAIN routing. |

## Metrics
Exact/normalized accuracy, accepted-answer accuracy, accepted coverage, incorrect-accept count/rate, review rate, abstention rate, missing-answer detection, per-category results, model calls, latency median/p95/max. Every rate includes numerators and denominators in `metrics.json`.

Accuracy is always reported with coverage and incorrect acceptance. Refusing nearly every document is not an improvement.

## Custom / judge-supplied documents

`SUITE=directory INPUT_DIR=/path/to/docs [LABELS=/path/to/labels.json]` runs the same A/B/C comparison on PNG/JPEG/PDF documents supplied by a judge or user. Without labels, accuracy and coverage are reported as `null` and only routing counts (ACCEPT/REVIEW/ABSTAIN), raw predictions and failures are reported. Labels are read only by the harness and never sent to the model.
