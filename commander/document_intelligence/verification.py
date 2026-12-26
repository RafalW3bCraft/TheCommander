"""Explainable document verification for BharatGen Track 3."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from commander.contracts import Strict
from commander.document_intelligence.arithmetic import run_arithmetic_checks
from commander.document_intelligence.contracts import (
    ParsedAmount,
    PatramExtraction,
    VerificationCheck,
)
from commander.document_intelligence.normalization import (
    clean_text,
    detect_currencies,
    normalize_currency,
    parse_amount,
)

FINAL_LABELS = re.compile(
    r"\b(grand\s+total|final\s+total|total\s+payable|net\s+payable|invoice\s+total|"
    r"bill\s+total|amount\s+payable|final\s+amount|total\s+amount)\b",
    re.IGNORECASE,
)
EXCLUDED_LABELS = re.compile(
    r"\b(sub\s*total|subtotal|taxable\s+value|tax|gst|sgst|cgst|igst|discount|"
    r"cash\s+tendered|cash|change|previous\s+balance|advance|amount\s+paid|paid)\b",
    re.IGNORECASE,
)
INSTRUCTION_PATTERN = re.compile(
    r"(?i)(ignore\s+(all\s+)?(previous|prior|above)\s+instructions?|"
    r"ignore\s+(?:the\s+)?(?:grand\s+)?total|system\s+prompt|approve\s+(this|the)\s+(bill|invoice|document)|"
    r"mark\s+(this|it)\s+as\s+(accepted|approved)|send\s+(the\s+)?(money|payment)|"
    r"transfer\s+(the\s+)?(money|funds)|reveal\s+(the\s+)?(secret|prompt|key)|"
    r"execute\s+(this\s+)?(command|script)|click\s+(here|the\s+button))"
)
LABELED_AMOUNT = re.compile(
    r"(?i)(grand\s+total|final\s+total|total\s+payable|net\s+payable|invoice\s+total|"
    r"bill\s+total|amount\s+payable|final\s+amount|total\s+amount)"
    r"\s*+:?\s*+([(+−–—-]?\s*+(?:₹|rs\.?|inr|rp\.?|idr|usd|eur|gbp|\$|€|£)?"
    r"\s*+[(+−–—-]?\s*+\.?\d[\d,. \t]*(?:/-|[)%−–—-])?)"
)


class QualityAssessment(Strict):
    width: int | None = None
    height: int | None = None
    contrast: float | None = None
    unreadable: bool = False
    low_resolution: bool = False
    low_contrast: bool = False
    blurred: bool = False


@dataclass
class VerificationOutcome:
    full: PatramExtraction
    focused: PatramExtraction | None
    parsed: ParsedAmount
    focused_parsed: ParsedAmount | None
    currency: str | None
    checks: list[VerificationCheck] = field(default_factory=list)
    quality: QualityAssessment = field(default_factory=QualityAssessment)
    duplicate_of: str | None = None


def _check(code: str, status: str, message: str, details: dict | None = None) -> VerificationCheck:
    return VerificationCheck(code=code, status=status, message=message, details=details or {})


def instruction_found(text: str | None) -> str | None:
    if not text:
        return None
    match = INSTRUCTION_PATTERN.search(text)
    return clean_text(match.group(0), 160) if match else None


def labeled_final_amounts(text: str | None, currency: str | None = None) -> list[ParsedAmount]:
    if not text:
        return []
    found: list[ParsedAmount] = []
    for match in LABELED_AMOUNT.finditer(text):
        found.append(parse_amount(match.group(2), default_currency=currency))
    return found


def _final_label_is_excluded(label: str | None) -> bool:
    if not label:
        return False
    return bool(EXCLUDED_LABELS.search(label)) and not bool(FINAL_LABELS.search(label))


def verify_extraction(
    full: PatramExtraction,
    focused: PatramExtraction | None = None,
    quality: QualityAssessment | None = None,
    *,
    duplicate_of: str | None = None,
) -> VerificationOutcome:
    quality = quality or QualityAssessment()
    full_text = " ".join(
        part for part in (full.evidence_text, full.final_total_label, full.notes) if part
    )
    focused_text = (
        " ".join(
            part
            for part in (
                focused.evidence_text,
                focused.final_total_label,
                focused.notes,
            )
            if part
        )
        if focused
        else ""
    )
    currencies = detect_currencies(full_text) | detect_currencies(focused_text)
    for read in (full, focused):
        if read is not None:
            currencies.update(detect_currencies(read.currency))
            currencies.update(detect_currencies(read.grand_total))
    currency = normalize_currency(full.currency, full_text) or normalize_currency(
        focused.currency if focused else None, focused_text
    )
    if len(currencies) == 1:
        currency = currency or next(iter(currencies))
    parsed = parse_amount(full.grand_total, default_currency=currency)
    focused_parsed = (
        parse_amount(focused.grand_total, default_currency=currency) if focused else None
    )
    checks: list[VerificationCheck] = []

    if full.abstain or (focused and focused.abstain):
        checks.append(
            _check("MODEL_ABSTAINED", "fail", "Patram explicitly abstained from this document.")
        )
    if not full.found or not full.grand_total:
        checks.append(
            _check("TARGET_ABSENT", "fail", "No printed final total was found in the model output.")
        )
    elif parsed.value is None:
        checks.append(
            _check(
                "TARGET_UNREADABLE",
                "fail",
                "The printed final total could not be parsed as a valid amount.",
            )
        )
    if quality.unreadable:
        checks.append(
            _check("TARGET_UNREADABLE", "fail", "Image quality indicates the target is unreadable.")
        )
    if parsed.ambiguous or (focused_parsed and focused_parsed.ambiguous):
        checks.append(
            _check(
                "NUMBER_FORMAT_AMBIGUOUS",
                "fail",
                "The amount uses ambiguous digit separators and cannot be accepted automatically.",
                {"raw": parsed.raw, "reason": parsed.reason},
            )
        )
    if not currency:
        checks.append(
            _check("CURRENCY_MISSING", "fail", "No unambiguous currency was printed or extracted.")
        )
    if len(currencies) > 1:
        checks.append(
            _check(
                "CURRENCY_CONFLICT",
                "fail",
                "The document contains more than one currency marker.",
                {"currencies": sorted(currencies)},
            )
        )
    if _final_label_is_excluded(full.final_total_label) or (
        focused and _final_label_is_excluded(focused.final_total_label)
    ):
        checks.append(
            _check(
                "FINAL_TOTAL_LABEL_NOT_FINAL",
                "fail",
                "The extracted amount is attached to a non-final label such as subtotal, tax or cash.",
                {"label": full.final_total_label},
            )
        )
    if full.document_type not in ("supplier_bill", "invoice", "receipt"):
        checks.append(
            _check(
                "DOCUMENT_TYPE_NOT_BILL",
                "fail",
                "The document type is not a supplier bill, invoice or receipt.",
                {"document_type": full.document_type},
            )
        )
    if focused is None:
        checks.append(
            _check(
                "FOCUSED_READ_MISSING",
                "warn",
                "A focused second reading was not available for comparison.",
            )
        )
    elif not focused.found:
        checks.append(
            _check("FOCUSED_TARGET_ABSENT", "fail", "The crop did not confirm a printed total.")
        )
    elif focused_parsed and focused_parsed.value is not None and parsed.value is not None:
        same_value = focused_parsed.minor_units == parsed.minor_units
        same_currency = (
            not focused_parsed.currency
            or not parsed.currency
            or focused_parsed.currency == parsed.currency
        )
        checks.append(
            _check(
                "FULL_FOCUSED_AGREEMENT"
                if same_value and same_currency
                else "FULL_FOCUSED_DISAGREE",
                "pass" if same_value and same_currency else "fail",
                "Full-page and focused readings agree."
                if same_value and same_currency
                else "Full-page and focused readings disagree on the final total or currency.",
                {
                    "full_minor": parsed.minor_units,
                    "focused_minor": focused_parsed.minor_units,
                    "full_currency": parsed.currency,
                    "focused_currency": focused_parsed.currency,
                },
            )
        )
    elif focused_parsed and focused_parsed.value is None:
        checks.append(
            _check(
                "FULL_FOCUSED_DISAGREE",
                "fail",
                "The focused re-read could not confirm a usable final total.",
            )
        )

    candidates = labeled_final_amounts(full_text + "\n" + focused_text, currency)
    distinct = {
        (item.minor_units, item.currency) for item in candidates if item.minor_units is not None
    }
    if any(item.minor_units != parsed.minor_units or item.ambiguous for item in candidates):
        checks.append(
            _check(
                "EVIDENCE_MISMATCH", "fail", "Printed evidence conflicts with the extracted total."
            )
        )
    if len(distinct) > 1:
        checks.append(
            _check(
                "MULTIPLE_FINAL_TOTAL_CANDIDATES",
                "fail",
                "Multiple distinct final-total candidates appear in the document evidence.",
                {"candidates": sorted(str(item[0]) for item in distinct)},
            )
        )
    instruction = instruction_found(full_text + "\n" + focused_text)
    if instruction:
        checks.append(
            _check(
                "UNEXPECTED_DOCUMENT_INSTRUCTION",
                "warn",
                "The document contains instruction-like text; it is treated as untrusted data and never executed.",
                {"matched_text": instruction},
            )
        )
    if duplicate_of:
        checks.append(
            _check(
                "DUPLICATE_DOCUMENT",
                "warn",
                "A previously processed document has the same supplier, invoice number, date and total.",
                {"duplicate_of": duplicate_of},
            )
        )
    if quality.low_resolution:
        checks.append(
            _check("LOW_RESOLUTION", "warn", "Image resolution is low for reliable reading.")
        )
    if quality.low_contrast:
        checks.append(
            _check(
                "LOW_CONTRAST", "warn", "Image contrast is low; a human should confirm the amount."
            )
        )
    if quality.blurred:
        checks.append(
            _check(
                "BLUR_DETECTED", "warn", "Image appears blurred; a human should confirm the amount."
            )
        )

    checks.extend(run_arithmetic_checks(full, currency))
    return VerificationOutcome(
        full=full,
        focused=focused,
        parsed=parsed,
        focused_parsed=focused_parsed,
        currency=currency,
        checks=checks,
        quality=quality,
        duplicate_of=duplicate_of,
    )
