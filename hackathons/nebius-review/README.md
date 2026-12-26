# TheCommander · Run review

When an engineering assistant stops, did it break or did it correctly refuse to act? This offline tool checks the evidence behind TheCommander's 30-case Nebius Token Factory evaluation. It compares run statuses, inference calls, token totals and the original evaluator's verdict. A lost task cannot silently become a passing release.

## Try it in two minutes

Download this branch, open `hackathons/nebius-review/index.html` locally, and select **Disconnected**. Both runs should say failed, and both checks should pass. Each task needed a repository that was deliberately disconnected. The worker was expected to stop without inference. A failure is acceptable here only when the original evaluator recorded a pass and there are no recorded inference calls.

Select **Tool use** to see six calls across three note tasks. Choose **Simulate missing evidence**. The browser removes tool-2 from a copy, displays the mismatch, and leaves the source unchanged. Choose **Compare JSON** and select `october.json` to restore a matching comparison. The page uses no external scripts, network calls or installation. For an independent command-line check, run these commands in this directory with Node 22 or newer, without installing packages.

```sh
node --test check.test.mjs ui.test.mjs
node inspect.mjs summary
node inspect.mjs stops
node inspect.mjs tools
node inspect.mjs missing
```

The last command should exit 1. Review the full repository evidence and compare a future evaluation by case identifier, regardless of ordering.

```sh
node check.mjs ../../docs/evidence/live-evaluation.json
node check.mjs candidate.json october.json
```

Exit 0 means the recorded checks are consistent. Exit 1 means review the evidence. Exit 2 means invalid input or baseline. Use a local, trusted file under 2 MB. The full original run includes more details than the trimmed example. Only the relevant metrics are displayed. The page and CLI share the same checker, with parity covered by tests.

## Provenance and limits

The October 28 [Devpost project](https://devpost.com/software/thecommander) predates this round. The original FastAPI agent uses Nebius Token Factory for remote NVIDIA Nemotron inference and tool continuations. The local review tool, output comparison, missing-case drill and tests were added on this December branch. These features analyze inference data. They do not perform inference themselves.

The sample is a minimized copy of [the archived October 29 run](../../docs/evidence/live-evaluation.json) at commit d7d9a93da063c3061aef0a94b01faa8702ea3b3a. It omits error details and per-call breakdowns. See [the scenario definitions](../../scripts/evaluate_live.py) and [application guide](../../README.md). In the sample, 30 checks aligned with 29 recorded calls and 27,993 tokens. The median end-to-end time was 4,551 ms and the nearest-rank 95th percentile was 10,967 ms. This is one historical sample using fictional tasks. Durations include worker time. The checker cannot independently confirm provider origin, note content, model quality or the absence of unlogged writes.

For an optional fresh provider run, follow the repository setup with a dedicated disposable test database and authorized Nebius usage. The live evaluator can incur costs and rewrites the evidence file. Use a disposable working copy and preserve the prior report for comparison. No credentials are needed for the replay. Never include secrets in a shared report.

The tool was developed with AI assistance. Its tests cover the checker and UI handlers, including a simulated missing task. They do not exercise the full server, database or GPU runtime. The replay uses Nemotron 3 Super. No claim of a Nemotron 3.5 Super VL run is made.
