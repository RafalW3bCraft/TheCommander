"""Deterministic ACCEPT / REVIEW / ABSTAIN routing with no confidence percentages."""

from commander.document_intelligence.contracts import DecisionResult
from commander.document_intelligence.verification import VerificationOutcome

ABSTAIN_CODES = {
    "MODEL_ABSTAINED",
    "TARGET_ABSENT",
    "TARGET_UNREADABLE",
    "DOCUMENT_TYPE_NOT_BILL",
}


def decide(outcome: VerificationOutcome) -> DecisionResult:
    checks = outcome.checks
    statuses = {check.status for check in checks}
    blocking = [check for check in checks if check.status == "fail"]
    warnings = [check for check in checks if check.status == "warn"]

    parse_error = next(
        (check for check in blocking if check.code in ("MODEL_PARSE_ERROR", "FOCUSED_PARSE_ERROR")),
        None,
    )
    if parse_error:
        return DecisionResult(
            status="REVIEW",
            normalized_value=None,
            currency=outcome.currency,
            reason=parse_error.message,
            evidence={"check_codes": [check.code for check in checks]},
        )

    if outcome.parsed.value is None or any(check.code in ABSTAIN_CODES for check in blocking):
        reason = next(
            (check.message for check in blocking if check.code in ABSTAIN_CODES),
            "No usable printed final total could be established from the document.",
        )
        return DecisionResult(
            status="ABSTAIN",
            normalized_value=None,
            currency=outcome.currency,
            reason=reason,
            evidence={"check_codes": [check.code for check in checks]},
        )

    if blocking or warnings or "pass" not in statuses:
        reason = (
            (blocking or warnings)[0].message
            if (blocking or warnings)
            else ("No positive verification checks were available.")
        )
        return DecisionResult(
            status="REVIEW",
            normalized_value=str(outcome.parsed.value),
            currency=outcome.currency,
            reason=reason,
            evidence={
                "minor_units": outcome.parsed.minor_units,
                "failed": [check.code for check in blocking],
                "warnings": [check.code for check in warnings],
            },
        )

    return DecisionResult(
        status="ACCEPT",
        normalized_value=str(outcome.parsed.value),
        currency=outcome.currency,
        reason="Single final total agreed across readings and passed all applicable checks.",
        evidence={
            "minor_units": outcome.parsed.minor_units,
            "check_codes": [check.code for check in checks],
        },
    )
