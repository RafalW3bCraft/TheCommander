# Demonstration Script (target ≤ 3 minutes, not recorded)

- 0:00–0:20 — Problem: repair-shop bills have multiple similar totals and silent OCR errors are costly.
- 0:20–0:50 — Upload a fictional bill; show Patram runtime/model status and raw full-page read.
- 0:50–1:25 — Show focused re-read, arithmetic checks, label filtering and conflict/duplicate warnings.
- 1:25–1:50 — Show ACCEPT, REVIEW and ABSTAIN states; open the review workspace and correct a value with audit history.
- 1:50–2:30 — Show A/B/C baseline comparison with accuracy, coverage and incorrect-accept counts from a real live run.
- 2:30–2:50 — Show one difficult/failed case and the exact reproduction command.
- 2:50–3:00 — State limitations and repository location.

Record only after live Patram evaluation and deployment verification. Do not use test-double output as Patram footage.

## Opening narration · about 55 seconds

A repair shop gets a bill. The subtotal is eleven hundred rupees. With tax, the printed total is twelve hundred and ninety-eight. Which number goes into the ledger? A confident wrong answer could slip through unnoticed. TheCommander helps a reviewer catch that mistake. Choose a project and upload a sample bill. Patram reads the page, then takes a second look at the area around the total. TheCommander compares both readings, checks the currency, and verifies the arithmetic when enough information is printed. Open the review queue to see why a bill was flagged. Compare the amount with the original, record a correction, and export the audit history. When the total is missing or unreadable, the system can abstain. No decision triggers a payment. The key question is how many bills can pass those checks, and how often an accepted answer is still wrong.

## Recording notes

Use the signed-in Documents workspace with a fictional sample and a verified live Patram endpoint. Show the two readings and the final status exactly as they occurred. Show the next example if the model abstains. Display the development and held-out split before moving to the public benchmark. Include one difficult example and the unedited failure reason. Do not show tokens, browser profiles, private receipts or contact details.
