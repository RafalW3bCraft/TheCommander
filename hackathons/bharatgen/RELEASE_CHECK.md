# BharatGen release check · 26 December 2026

**Decision: hold publication.** Track 3 needs measured Patram evidence. A successful application build or a scripted evaluation cannot establish extraction accuracy.

## What changed

- Receipt checks now hold contradictory currencies, uncertain numbers, missing crop targets, inconsistent printed evidence and instruction-like text for review. Manual corrections must use an unambiguous amount and a matching currency.
- The single-pass cost counts only the first read. B always uses the crop. C uses it when the worker would request it. An absent required currency no longer counts as correct. The report separates development, held-out and test counts.
- The benchmark generator prints the inconsistent line amount, and the supplier heading is readable. The pinned CORD export was checked independently. See [dataset notes](DATASET.md).
- Switching projects clears pending file and review state. Reviewers can filter by decision. The upload panel explains permitted samples.
- PNG and JPEG are the only accepted raster decoders. Check dimensions before decoding, and limit PDF raster dimensions. The private runtime now requires a bearer key, serializes model initialization and rejects revision mismatch.
- A cancellation during a model read now prevents publishing the late decision. Evidence and job completion share a transaction. Disabled document workers no longer advertise a heartbeat.
- The evaluation report separates accuracy, coverage and review rates by split with explicit denominators. Held-out runs exclude CORD. Judge labels with a missing amount key or conflicting currency are rejected.
- The live submission script requires a Git revision and checks tracked files for changes. The evaluation CLI checks endpoint transport and pinned revision before sending any documents.
- The amount parser preserves leading decimals and rejects signed totals, conflicting currencies and malformed grouping for automatic acceptance. Signed evidence also prevents posting a positive amount.
- Method C counts the crop and its latency only when the worker would request it. The live runner checks the exact Patram revision and the scored CORD pixels and labels before inference.
- The report compares the three methods on matched bills. Each split shows wrong accepts caught, retained and introduced, alongside correct accepts sent to review or abstention.
- The release script runs the application, memory and frontend dependency audits and the configured-secret check independently after the build and tests. Any failure blocks the release. A failed memory setup also blocks release, without scanning a substitute environment.

## Release risks

The main application dependency audit flags Pillow 13.0.0 under CVE-2026-137940. The [upstream advisory](https://osv.dev/vulnerability/GHSA-rr9w-vmjp-9cg9) concerns ImageMath integer operations. This application does not use ImageMath. The decoder allowlist and a disguised-TIFF regression check limit the input surface. The dependency finding remains open. Upgrade and rerun the audit when a fixed package is available. Do not disable the audit.

The memory dependency audit separately identified Transformers 5.21.1. The updated lock uses 5.25.0. A repeat audit found no known issues in the packages it could check. It skipped the CPU-specific Torch distribution. The GPU build now reads its requirements from one manifest. The dependency resolver selected CUDA 13 libraries for Linux x86-64. The runtime now includes torchvision and einops, and a failed model initialization leaves the service cold. See [offline runtime checks](../../patram_runtime/README.md#offline-runtime-checks). Verify driver compatibility, Docker startup and gated model loading on the target host. The GPU requirements audit also flags Pillow.

Before enabling document processing, deploy a private GPU endpoint with the pinned model and a shared runtime secret. Configure the web service and document worker with identical model, revision, adapter and endpoint settings. The default Render blueprint leaves this feature disabled. Check the live owner and isolated user workflows, worker health, backup recovery and domain TLS before release. Confirm deployment-specific operator contact and retention practices for the policy drafts.

## Submission order

1. Run [the full evidence script](REPRODUCE.md#full-track-3-evidence-run) against the live endpoint. Inspect errors and retain the exact model revision and commit.
2. Update [the write-up](PROJECT_DESCRIPTION.md) and [results](RESULTS.md) with measured tables and one inspected failure.
3. Record a live demonstration using fictional documents. Verify the public video, repository and reports from a signed-out session.
4. Disclose the pre-existing assistant and new document work. Verify the entry in HackerEarth and save its receipt. Check the dashboard before retrying.
