# Results

## Live Patram 1.5 results
**Not run.** No authorized GPU or accepted Hugging Face access was available in this environment. No live Patram accuracy, latency or VRAM result is claimed.

## Historical harness verification (test double only — NOT model accuracy)
`evaluation/fixture-run/` contains a 60-case run using `TestDoubleAdapter`. It verifies that the A/B/C baselines, metrics, JSONL outputs and manifest work end to end. It must not be presented as Patram performance.

| Configuration | Accepted | Accepted correct | Accepted accuracy | Accepted coverage | Incorrect accepts | Review rate | Abstain rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| A — Raw single pass | 50/60 | 50/50 | 1.00 | 0.833 | 0 | 0.00 | 0.167 |
| B — Focused re-read | 50/60 | 50/50 | 1.00 | 0.833 | 0 | 0.00 | 0.167 |
| C — Commander verified | 35/60 | 35/35 | 1.00 | 0.583 | 0 | 0.25 | 0.167 |

These numbers come from scripted fixtures, not Patram. On a real GPU host run `REPRODUCE.md` and write `RESULTS.md` from the measured live output.

## Reproducibility update · 26 December 2026

The original fixture folder is historical. Its single-pass model cost and synthetic layout have been superseded. Rerunning the revised fixture suite produced 180 method rows for 60 cases, with 60 reads attributed to A, 120 to B and 110 to C. Ten scripted first reads had no usable candidate. C skipped the crop for those decisions. The public test export passed integrity checks for 95 labelled receipts. Use [the live runner](REPRODUCE.md#full-track-3-evidence-run) for measured numbers.
