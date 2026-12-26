# TheCommander | A second look at supplier bills

**BharatGen Patram Innovision · Track 3 · Working draft pending live evaluation**

## The problem

A repair shop receives an invoice for ₹1,100 in parts plus ₹198 in GST. A reader can transcribe both amounts correctly and still post ₹1,100 to the ledger. The shop needs the final payable amount, a reason to trust it and a way to find the bills worth checking.

## How a bill moves through the system

1. A reviewer selects a project and uploads a public or synthetic bill. The worker validates the file and renders the pages.
2. Patram 1.5 reads the full page and locates the printed total. When the first reading returns a candidate, a second prompt asks it to read the cropped region. Neither prompt receives the answer key.
3. TheCommander checks the two values and currencies, rejects non-final labels and tests the arithmetic supported by the printed fields. It flags conflicting evidence, ambiguous separators and poor scans.
4. **ACCEPT** identifies a total that passed the checks. **REVIEW** puts conflicting evidence in front of a person. **ABSTAIN** records that a usable total could not be established. The reviewer can inspect the source, correct the result and export both decisions. No payment is initiated.

## How we measure silent errors

A uses the full-page prediction alone. B requires agreement with a second reading. C adds the verification rules. All three use the same initial read, and C reuses B’s crop when it has a candidate. Report the cost per method separately from the actual shared inference cost.

For each split, report correct accepts divided by all accepts, accepts divided by labelled bills, the count of wrong accepts, review rate and abstention rate. For missing totals, count only an abstention as a successful detection. A method with zero accepts has undefined accepted accuracy.

| Evaluation set | Input status | Measured Patram results |
|---|---|---|
| Fictional Indian bills | 30 development and 30 held-out cases across five categories | Pending |
| NAVER CLOVA CORD v2 | 100 test receipts exported, 95 with a labelled total, 5 excluded | Pending |

The evaluation software has been exercised with scripted responses. Those checks provide no estimate of Patram accuracy. A live run must supply the comparison table and an observed failure before submission.

## Failure modes and next steps

Two reads can agree on the same wrong figure. A crop may omit a currency symbol or contain a second total. Very conservative rules can also send too many correct answers to a person. Review incorrect accepts first, then compare the workload for each method on the held-out split. The Indonesian receipts test transfer across formats and currencies. Their results should remain separate from the Indian cases.

## Reproduce and inspect

[Public source](https://github.com/RafalW3bCraft/TheCommander) · [Evaluation instructions](REPRODUCE.md) · [Benchmark provenance](DATASET.md) · [Existing and new work](EXISTING_VS_NEW.md)

The base assistant existed before the competition. The new submission covers Patram document reading, verification, the review workspace and the evaluation harness.
