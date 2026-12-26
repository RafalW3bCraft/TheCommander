# BharatGen Patram Innovision — Track 3 (Zero Silent Errors)

TheCommander Document Intelligence is an additive Track 3 implementation that reads supplier bills and receipts with the official `bharatgenai/Patram1.5-7B` model, verifies the printed final total with deterministic checks, and routes every answer to **ACCEPT**, **REVIEW** or **ABSTAIN**.

## Official event facts verified on 2026-12-21
- Official site: https://bharatgen.hackerearth.com/
- Registration/submission: https://www.hackerearth.com/community/challenges/hackathon/bharatgen-hackathon-2026/
- Published event dates: **18–28 December 2026**
- Published deadline: **28 December 2026, 11:59 PM IST**
- Model: https://huggingface.co/bharatgenai/Patram1.5-7B
- Preferred track: **Track 3 — Zero silent errors**
- Published judging weights: Evaluation quality 25, Results 25, Use of Patram 1.5 20, Problem and impact 15, Demo and documentation 15 (100 points total).
- Required submission: video up to 3 minutes, write-up up to 2 pages, public repository, one script that runs the evaluation and prints results, and evaluation evidence. Organisers independently test on documents of their own.

## What is implemented
- Bounded PNG/JPEG/PDF upload, page rasterization and quality assessment.
- Real Patram HTTP adapters for vLLM and the separate Transformers GPU runtime.
- Strict structured extraction and versioned prompts.
- Decimal/integer minor-unit normalization, label filtering, arithmetic checks, full-vs-focused comparison, duplicate and prompt-injection warnings.
- ACCEPT/REVIEW/ABSTAIN policy with explainable reasons and no confidence percentages.
- Human review workspace with raw model reads, checks, corrections and audit history.
- Deterministic 60-document Indian stress suite and A/B/C baseline evaluation harness.
- One-command evaluation script (`run_evaluation.sh`) that prints the report and supports judge-supplied document directories (`SUITE=directory`) with optional labels.
- Clearly labelled test double for offline tests/browser verification.

## Verified status
- Backend, PostgreSQL and Chromium browser tests pass with the **test double**.
- **Real Patram 1.5 GPU inference has not been executed in this environment** because no authorized GPU/Hugging Face access was available. No live Patram accuracy is claimed.
- CORD v2 test data exported privately. 95 of 100 receipts have a labelled total. Live inference is pending. No dataset images are redistributed.
- See `RESULTS.md`, `MODEL_SETUP.md`, `REPRODUCE.md`, `PROJECT_DESCRIPTION.md`, `ELIGIBILITY_AND_REUSE.md` and `SUBMISSION_CHECKLIST.md`.
