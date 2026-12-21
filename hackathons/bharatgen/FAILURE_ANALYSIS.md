# Failure Analysis

## Implemented safety routes
- **Absent/unreadable target** → ABSTAIN (`TARGET_ABSENT`, `TARGET_UNREADABLE`, `MODEL_ABSTAINED`).
- **Wrong document type** → ABSTAIN (`DOCUMENT_TYPE_NOT_BILL`).
- **Conflicting full/focused reads** → REVIEW (`FULL_FOCUSED_DISAGREE`).
- **Multiple final-total candidates** → REVIEW (`MULTIPLE_FINAL_TOTAL_CANDIDATES`).
- **Arithmetic mismatch** → REVIEW (`ARITHMETIC_*`).
- **Ambiguous separators/currency** → REVIEW (`NUMBER_FORMAT_AMBIGUOUS`, `CURRENCY_MISSING`, `CURRENCY_CONFLICT`).
- **Non-final label** (subtotal/tax/cash/change) → REVIEW (`FINAL_TOTAL_LABEL_NOT_FINAL`).
- **Prompt-like document text** → REVIEW (`UNEXPECTED_DOCUMENT_INSTRUCTION`), never executed.
- **Duplicate document** → REVIEW (`DUPLICATE_DOCUMENT`).
- **Malformed model output** → REVIEW (`MODEL_PARSE_ERROR`); infrastructure failure → job `failed`, never ABSTAIN.

## Known failure modes / limitations
- Patram 1.5 has not been evaluated live in this environment.
- Quality heuristics are intentionally conservative and may route readable low-contrast documents to REVIEW.
- Duplicate detection is based on supplier, invoice number, date and normalized total; missing identity fields reduce duplicate sensitivity.
- CORD v2 Indonesian receipts require separate reporting and a prompt/label adaptation check.
- The current target field is the printed final total; broader field extraction is implemented structurally but not yet benchmarked.
