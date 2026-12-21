# TheCommander Document Intelligence — Zero Silent Errors on Indian Supplier Bills

**Track:** BharatGen Patram Innovision — Track 3 (Zero silent errors)  
**Model:** `bharatgenai/Patram1.5-7B` (Apache-2.0, pinned revision)  
**Repository:** https://github.com/RafalW3bCraft/TheCommander  
**Evaluation command:** `./hackathons/bharatgen/run_evaluation.sh`

## Problem

Small Indian businesses and repair shops receive supplier bills, receipts and parts records that mix subtotals, discounts, GST, round-off, cash tendered, change and several similar-looking totals. A single OCR or model misread can silently corrupt bookkeeping. Generic extraction systems often return a confident-looking number even when the document is unreadable, contradictory or arithmetically inconsistent.

Track 3 asks how to make Patram's answers trustworthy without a person checking every document. Our answer is not a higher confidence score. It is a verification pipeline that can **accept**, **send to human review**, or **abstain** with an explicit, auditable reason.

## What we built

TheCommander Document Intelligence is integrated into the existing owner-controlled assistant as a Documents workspace:

1. **Bounded upload and preprocessing** — PNG/JPEG/PDF validation, page rendering, image quality assessment and focused evidence cropping.
2. **Patram 1.5 reads the document** — full-page read followed by a focused re-read of the detected total region. Both reads come from Patram through our vLLM or Transformers runtime adapters. We do not substitute a commercial OCR API and present it as Patram output.
3. **Deterministic verification** — required-field checks, label filtering (rejecting subtotal/tax/cash/change as the final total), currency and number-format checks, line-item and tax arithmetic, full-vs-focused agreement, multiple-candidate detection, duplicate detection, unreadable-document checks and prompt-injection warnings.
4. **Three-state decision** — every answer becomes **ACCEPT**, **REVIEW** or **ABSTAIN**. We do not display arbitrary confidence percentages. Document text is untrusted data and can never authorize tools or external actions.
5. **Human review workspace** — original document with zoom/page navigation, extracted fields, raw model response, verification checks, conflict explanations, correction form and audit trail. Human corrections are stored separately from automatic model accuracy.
6. **Evaluation harness** — A/B/C baselines on identical inputs, deterministic 60-document Indian stress suite, CORD v2 loader, judge-supplied document directory mode, raw predictions, failures, manifest and a one-command script that prints results.

## Architecture

```
Browser -> FastAPI /api/documents -> PostgreSQL jobs/assets
                                        -> Document worker
                                             -> Patram 1.5 GPU runtime (vLLM or Transformers)
                                             -> deterministic checks -> ACCEPT/REVIEW/ABSTAIN
                                             -> review, corrections, evidence export
```

Original bytes, rendered pages, raw model reads, normalized values, checks, decisions and human corrections are stored separately so any result can be reproduced and audited.

## Evaluation method

We compare three configurations on the same model revision, prompts, preprocessing and inputs:

- **A — Raw single pass:** one full-page Patram read; naive acceptance.
- **B — Focused re-read:** full read plus focused crop; accept only when both agree.
- **C — TheCommander verified:** focused re-read plus deterministic checks and ACCEPT/REVIEW/ABSTAIN routing.

Metrics include accepted-answer accuracy, accepted coverage, incorrect-accept count/rate, review rate, abstention rate, missing-answer detection, model calls and latency. Accuracy is always reported with coverage; refusing almost every document is not treated as an improvement.

The 60-document synthetic suite covers clean bills (20), blurred/skewed scans (10), confusing totals/discounts (10), missing/unreadable totals (10) and inconsistent arithmetic (10), split 30 dev / 30 held-out. Ground truth is kept out of images and model inputs. CORD v2 (CC-BY-4.0) is supported for a separate Indonesian-receipt comparison and is not redistributed.

## Honest status

The verification pipeline, human review, evaluation harness, synthetic suite, CORD loader, custom-document mode and test-double harness run are implemented and tested. **Real Patram 1.5 GPU inference and live benchmark numbers have not yet been executed** because this development environment had no authorized GPU or accepted Hugging Face access. The fixture run in `evaluation/fixture-run/` verifies harness behaviour only and is clearly labelled as not model accuracy. Live results will be written to `RESULTS.md` from a real GPU run; no numbers are fabricated.

## Real-world impact

For a repair shop, the most valuable outcome is not "99% accurate OCR" but "this bill's final total is safe to post, this one needs a human look, and this one cannot be read". Routing uncertain documents to review while abstaining on unusable ones directly targets silent accounting errors, and the review queue gives the shop owner a simple daily workflow.

## Limitations

- The benchmark target is the printed final total; other fields are structurally extracted but not yet benchmarked.
- Conservative quality checks may route readable low-contrast documents to REVIEW.
- Duplicate detection needs supplier/invoice identity fields.
- CORD v2 uses Indonesian receipts and needs separate reporting.
- Patram 1.5 is gated and needs ~20 GB+ VRAM for BF16 inference.

## Links

- Repository: https://github.com/RafalW3bCraft/TheCommander
- Model setup: `hackathons/bharatgen/MODEL_SETUP.md`
- Reproduction: `hackathons/bharatgen/REPRODUCE.md`
- Results and limitations: `hackathons/bharatgen/RESULTS.md`, `FAILURE_ANALYSIS.md`
- Existing vs new work: `hackathons/bharatgen/EXISTING_VS_NEW.md`
