"""Explainable arithmetic checks over normalized bill components."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from commander.document_intelligence.contracts import (
    PatramExtraction,
    VerificationCheck,
)
from commander.document_intelligence.normalization import parse_amount, parse_quantity


def _minor(raw: str | None, currency: str | None) -> int | None:
    parsed = parse_amount(raw, default_currency=currency)
    return None if parsed.ambiguous else parsed.minor_units


def _signed_minor(raw: str | None, currency: str | None) -> int | None:
    if raw is None or not str(raw).strip():
        return None
    text = str(raw).strip()
    negative = text.startswith("-") or text.startswith("−")
    value = _minor(text.lstrip("-−+").strip(), currency)
    if value is None:
        return None
    return -value if negative else value


def _percent_minor(raw: str, base_minor: int) -> int | None:
    if "%" not in raw:
        return None
    try:
        rate = Decimal(raw.replace("%", "").strip())
    except InvalidOperation:
        return None
    if not rate.is_finite() or rate < 0 or rate > 100:
        return None
    return int((Decimal(base_minor) * rate / 100).quantize(Decimal("1")))


def check_line_items(extraction: PatramExtraction, currency: str | None) -> VerificationCheck:
    comparable = 0
    failures: list[dict] = []
    for index, item in enumerate(extraction.line_items):
        if not (item.quantity and item.unit_price and item.line_total):
            continue
        quantity = parse_quantity(item.quantity)
        unit = _minor(item.unit_price, currency)
        total = _minor(item.line_total, currency)
        if quantity is None or unit is None or total is None:
            failures.append({"line": index, "reason": "unparseable line amount"})
            continue
        comparable += 1
        expected = int((quantity * Decimal(unit)).quantize(Decimal("1")))
        if abs(expected - total) > 1:
            failures.append(
                {
                    "line": index,
                    "expected_minor": expected,
                    "printed_minor": total,
                    "description": item.description[:120],
                }
            )
    if not comparable and not failures:
        return VerificationCheck(
            code="ARITHMETIC_LINE_ITEMS",
            status="not_applicable",
            message="Line-item quantities and prices were not complete enough to compare.",
        )
    if failures:
        return VerificationCheck(
            code="ARITHMETIC_LINE_ITEMS",
            status="fail",
            message="One or more quantity × unit-price calculations disagree with the printed line total.",
            details={"failures": failures, "comparable": comparable},
        )
    return VerificationCheck(
        code="ARITHMETIC_LINE_ITEMS",
        status="pass",
        message="All complete line items agree with quantity × unit price.",
        details={"comparable": comparable},
    )


def check_subtotal(extraction: PatramExtraction, currency: str | None) -> VerificationCheck:
    if not extraction.subtotal or not extraction.line_items:
        return VerificationCheck(
            code="ARITHMETIC_SUBTOTAL",
            status="not_applicable",
            message="Subtotal or complete line items are absent.",
        )
    totals = [_minor(item.line_total, currency) for item in extraction.line_items]
    if any(total is None for total in totals):
        return VerificationCheck(
            code="ARITHMETIC_SUBTOTAL",
            status="not_applicable",
            message="One or more printed line totals are missing or unreadable.",
        )
    printed = _minor(extraction.subtotal, currency)
    if printed is None:
        return VerificationCheck(
            code="ARITHMETIC_SUBTOTAL",
            status="fail",
            message="Printed subtotal could not be parsed.",
        )
    calculated = sum(total for total in totals if total is not None)
    if calculated != printed:
        return VerificationCheck(
            code="ARITHMETIC_SUBTOTAL",
            status="fail",
            message="Printed subtotal does not equal the sum of line totals.",
            details={"calculated_minor": calculated, "printed_minor": printed},
        )
    return VerificationCheck(
        code="ARITHMETIC_SUBTOTAL",
        status="pass",
        message="Printed subtotal equals the sum of line totals.",
        details={"minor_units": printed},
    )


def check_discount(extraction: PatramExtraction, currency: str | None) -> VerificationCheck:
    if not extraction.discount or not extraction.subtotal:
        return VerificationCheck(
            code="ARITHMETIC_DISCOUNT",
            status="not_applicable",
            message="No discount and subtotal pair was printed.",
        )
    base = _minor(extraction.subtotal, currency)
    if base is None:
        return VerificationCheck(
            code="ARITHMETIC_DISCOUNT",
            status="fail",
            message="Discount base could not be parsed.",
        )
    if "%" in extraction.discount:
        expected = _percent_minor(extraction.discount, base)
        if expected is None:
            return VerificationCheck(
                code="ARITHMETIC_DISCOUNT",
                status="fail",
                message="Printed discount percentage could not be parsed.",
            )
        return VerificationCheck(
            code="ARITHMETIC_DISCOUNT",
            status="pass" if 0 <= expected <= base else "fail",
            message="Discount percentage produces a bounded amount against the printed subtotal.",
            details={"expected_minor": expected, "subtotal_minor": base},
        )
    discount = _minor(extraction.discount, currency)
    if discount is None or discount > base:
        return VerificationCheck(
            code="ARITHMETIC_DISCOUNT",
            status="fail",
            message="Printed discount is invalid or exceeds the subtotal.",
            details={"discount_minor": discount, "subtotal_minor": base},
        )
    return VerificationCheck(
        code="ARITHMETIC_DISCOUNT",
        status="pass",
        message="Printed discount is a valid amount against the subtotal.",
        details={"discount_minor": discount},
    )


def check_taxes(extraction: PatramExtraction, currency: str | None) -> VerificationCheck:
    if not extraction.taxes:
        return VerificationCheck(
            code="ARITHMETIC_TAXES",
            status="not_applicable",
            message="No tax lines were printed.",
        )
    base = _minor(extraction.subtotal, currency)
    failures: list[dict] = []
    compared = 0
    for index, tax in enumerate(extraction.taxes):
        if tax.rate and tax.amount and base is not None:
            expected = _percent_minor(tax.rate, base)
            printed = _minor(tax.amount, currency)
            if expected is None or printed is None or abs(expected - printed) > 1:
                failures.append(
                    {"line": index, "expected_minor": expected, "printed_minor": printed}
                )
            else:
                compared += 1
    if failures:
        return VerificationCheck(
            code="ARITHMETIC_TAXES",
            status="fail",
            message="One or more printed tax amounts disagree with the printed rate and subtotal.",
            details={"failures": failures},
        )
    if compared:
        return VerificationCheck(
            code="ARITHMETIC_TAXES",
            status="pass",
            message="Printed tax rates and amounts agree with the subtotal.",
            details={"compared": compared},
        )
    return VerificationCheck(
        code="ARITHMETIC_TAXES",
        status="not_applicable",
        message="Tax lines did not include both a rate and amount for comparison.",
    )


def _grand_total(extraction: PatramExtraction, currency: str | None) -> VerificationCheck:
    printed = _minor(extraction.grand_total, currency)
    if printed is None:
        return VerificationCheck(
            code="ARITHMETIC_GRAND_TOTAL",
            status="fail",
            message="The printed final total is absent or unreadable.",
        )
    subtotal = _minor(extraction.subtotal, currency)
    if subtotal is None and extraction.line_items:
        totals = [_minor(item.line_total, currency) for item in extraction.line_items]
        if totals and all(total is not None for total in totals):
            subtotal = sum(total for total in totals if total is not None)
    if subtotal is None:
        return VerificationCheck(
            code="ARITHMETIC_GRAND_TOTAL",
            status="not_applicable",
            message="No printed subtotal or complete line-item sum was available to verify the final total.",
        )
    expected = subtotal
    discount = _minor(extraction.discount, currency) if extraction.discount else 0
    if discount is not None:
        expected -= discount
    tax_values = [_minor(tax.amount, currency) for tax in extraction.taxes if tax.amount]
    if any(value is None for value in tax_values):
        return VerificationCheck(
            code="ARITHMETIC_GRAND_TOTAL",
            status="not_applicable",
            message="A printed tax amount was unreadable, so final-total arithmetic cannot be trusted.",
        )
    expected += sum(value for value in tax_values if value is not None)
    charges = (
        _minor(extraction.additional_charges, currency) if extraction.additional_charges else 0
    )
    if charges is not None:
        expected += charges
    round_off = _signed_minor(extraction.round_off, currency) if extraction.round_off else 0
    if round_off is not None:
        expected += round_off
    tolerance = 1 if extraction.round_off else 0
    if abs(expected - printed) > tolerance:
        return VerificationCheck(
            code="ARITHMETIC_GRAND_TOTAL",
            status="fail",
            message="Printed components do not add up to the printed final total.",
            details={"expected_minor": expected, "printed_minor": printed},
        )
    return VerificationCheck(
        code="ARITHMETIC_GRAND_TOTAL",
        status="pass",
        message="Printed components add up to the final total within the printed rounding allowance.",
        details={"expected_minor": expected, "printed_minor": printed},
    )


def check_cash_change(extraction: PatramExtraction, currency: str | None) -> VerificationCheck:
    if not (extraction.cash_tendered and extraction.change and extraction.grand_total):
        return VerificationCheck(
            code="ARITHMETIC_CASH_CHANGE",
            status="not_applicable",
            message="Cash tendered, change and final total were not all printed.",
        )
    cash = _minor(extraction.cash_tendered, currency)
    change = _minor(extraction.change, currency)
    total = _minor(extraction.grand_total, currency)
    if cash is None or change is None or total is None:
        return VerificationCheck(
            code="ARITHMETIC_CASH_CHANGE",
            status="fail",
            message="Cash tendered, change or final total could not be parsed.",
        )
    if cash - change != total:
        return VerificationCheck(
            code="ARITHMETIC_CASH_CHANGE",
            status="fail",
            message="Cash tendered minus change does not equal the printed final total.",
            details={"cash_minor": cash, "change_minor": change, "total_minor": total},
        )
    return VerificationCheck(
        code="ARITHMETIC_CASH_CHANGE",
        status="pass",
        message="Cash tendered minus change equals the printed final total.",
    )


def run_arithmetic_checks(
    extraction: PatramExtraction, currency: str | None
) -> list[VerificationCheck]:
    return [
        check_line_items(extraction, currency),
        check_subtotal(extraction, currency),
        check_discount(extraction, currency),
        check_taxes(extraction, currency),
        _grand_total(extraction, currency),
        check_cash_change(extraction, currency),
    ]
