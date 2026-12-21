# Eligibility and Reuse Position

**Status:** prepared for owner review; no external message has been sent.

## What the public event page says

Checked on 2026-12-21 at https://bharatgen.hackerearth.com/:

- Event dates: 18–28 December 2026; HackerEarth is the registration and submission platform.
- "Every track is open-ended. Choose your approach and show how well it works. Patram must do the document reading."
- Submission: video up to 3 minutes, write-up up to 2 pages, public repository, one script that runs the evaluation and prints results, and evaluation evidence.
- Judges first check completeness, rules and whether the submission runs, then test on documents of their own.

The public page does **not** explicitly prohibit extending an existing repository, but reuse/eligibility language in the full HackerEarth terms should be confirmed with organizers before submission.

## Separation of work

- **Pre-existing baseline:** commit `66dad75e2d1d258945b6f6754cc14d4bd79ddddf` (TheCommander core: auth, memory, projects, schedules, approvals, sandbox, Playwright tests). No Document Intelligence module existed at baseline.
- **New BharatGen work:** commits dated 2026-12-21 (inside the 18–28 December window) on `feature/patram-document-intelligence`: migration 014, `commander/document_intelligence/`, `patram_runtime/`, `frontend/src/DocumentsPage.tsx`, `frontend/e2e/documents.spec.ts`, synthetic suite, A/B/C evaluator, custom-document evaluation mode and BharatGen documentation.
- **General maintenance:** the stabilization commit `18206d6` is product maintenance, not BharatGen-specific model/evaluation work; it is disclosed in `EXISTING_VS_NEW.md`.

## Draft clarification message (not sent)

> Hello BharatGen/HackerEarth team, we are preparing a Track 3 submission that adds a new document-intelligence module to our existing open-source repository (TheCommander, MIT). The new Patram-based reading, verification, review and evaluation code was written during the 18–28 December event window, while the repository's unrelated core (auth, memory, schedules) pre-existed. Could you confirm whether extending an existing repository is eligible as long as the new Track 3 work is clearly separated and disclosed? Thank you.

Send only after explicit owner approval. Until confirmed, the submission can point judges directly to the new module, its commits and `EXISTING_VS_NEW.md`.
