"""Deterministic normalization of Indian bills and receipts using Decimal only."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from commander.document_intelligence.contracts import ParsedAmount

CURRENCY_PATTERNS = {
    "IDR": re.compile(r"(?:\bIDR\b|\bRp\.?(?=\s|\d|$)|\brupiah\b)", re.IGNORECASE),
    "INR": re.compile(r"(?:₹|\bINR\b|\bRs\.?\b|\brupees?\b)", re.IGNORECASE),
    "USD": re.compile(r"(?:\$|\bUSD\b|\bdollars?\b)", re.IGNORECASE),
    "EUR": re.compile(r"(?:€|\bEUR\b|\beuros?\b)", re.IGNORECASE),
    "GBP": re.compile(r"(?:£|\bGBP\b|\bpounds?\b)", re.IGNORECASE),
}


def detect_currencies(text: str | None) -> set[str]:
    if not text:
        return set()
    return {code for code, pattern in CURRENCY_PATTERNS.items() if pattern.search(text)}


def normalize_currency(raw: str | None, text: str | None = None) -> str | None:
    direct = detect_currencies(raw)
    if len(direct) == 1:
        return next(iter(direct))
    if len(direct) > 1:
        return None
    inferred = detect_currencies(text)
    return next(iter(inferred)) if len(inferred) == 1 else None


def _strip_number(raw: str) -> tuple[str, bool]:
    negative = bool(re.search(r"(^|\s)-\s*\d", raw))
    cleaned = raw
    for pattern in CURRENCY_PATTERNS.values():
        cleaned = pattern.sub(" ", cleaned)
    cleaned = re.sub(r"(?i)\b(?:only|rupees?|inclusive|incl\.?|tax|total|amount)\b", " ", cleaned)
    cleaned = cleaned.replace("/-", " ")
    cleaned = re.sub(r"[^0-9,.\-]", " ", cleaned)
    tokens = re.findall(r"-?\d[\d,.\s]*\d|-?\d", cleaned)
    if not tokens:
        return "", False
    negative = negative or bool(re.search(r"\d\s+\d", tokens[0]))
    token = tokens[0].replace(" ", "")
    if len(tokens) > 1:
        return token, True
    return token, negative


def _separator_is_ambiguous(token: str) -> bool:
    has_comma = "," in token
    has_dot = "." in token
    if has_comma and has_dot:
        last_comma = token.rfind(",")
        last_dot = token.rfind(".")
        decimal_sep = "," if last_comma > last_dot else "."
        return len(token) - token.rfind(decimal_sep) - 1 > 2
    if has_comma:
        groups = token.split(",")
        if len(groups) == 2 and 1 <= len(groups[1]) <= 2:
            return True
        if re.fullmatch(r"\d{1,2}(?:,\d{2})*,\d{3}", token):
            return False
        return not bool(re.fullmatch(r"\d{1,3}(?:,\d{3})+", token))
    if has_dot:
        decimals = len(token.split(".")[-1])
        return decimals > 2
    return False


def _to_decimal(token: str) -> Decimal | None:
    if not token:
        return None
    sign = -1 if token.startswith("-") else 1
    body = token.lstrip("-")
    has_comma = "," in body
    has_dot = "." in body
    try:
        if has_comma and has_dot:
            if body.rfind(",") > body.rfind("."):
                normalized = body.replace(".", "").replace(",", ".")
            else:
                normalized = body.replace(",", "")
        elif has_comma:
            normalized = body.replace(",", "")
        else:
            normalized = body
        value = Decimal(normalized) * sign
        return value if value.is_finite() else None
    except InvalidOperation:
        return None


def parse_amount(raw: str | None, *, default_currency: str | None = None) -> ParsedAmount:
    if raw is None or not str(raw).strip():
        return ParsedAmount(raw=raw)
    text = str(raw).strip()
    currency = normalize_currency(text) or default_currency
    token, extra_flag = _strip_number(text)
    if len(token) > 26:
        return ParsedAmount(raw=text, reason="Amount exceeds supported precision")
    if currency == "IDR" and re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?", token):
        token = token.replace(".", "").replace(",", ".")
    if not token:
        return ParsedAmount(raw=text, reason="No numeric amount found")
    ambiguous = _separator_is_ambiguous(token) or extra_flag
    value = _to_decimal(token)
    if value is None or value < 0:
        return ParsedAmount(raw=text, ambiguous=ambiguous, reason="Invalid or negative amount")
    minor = int((value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return ParsedAmount(
        raw=text,
        value=value,
        minor_units=minor,
        currency=currency,
        ambiguous=ambiguous,
        reason="Ambiguous numeric separators or multiple numbers" if ambiguous else None,
    )


def parse_quantity(raw: str | None) -> Decimal | None:
    if raw is None or not str(raw).strip():
        return None
    match = re.search(r"-?\d+(?:\.\d+)?", str(raw).replace(",", ""))
    if not match:
        return None
    try:
        value = Decimal(match.group(0))
    except InvalidOperation:
        return None
    return value if value >= 0 else None


def parse_date(raw: str | None) -> tuple[date | None, bool]:
    """Return (date, ambiguous) for common Indian invoice date formats."""
    if raw is None or not str(raw).strip():
        return None, False
    text = str(raw).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y", "%Y/%m/%d"):
        try:
            parsed = datetime.strptime(text, fmt).date()
            parts = re.findall(r"\d+", text)
            ambiguous = (
                len(parts) >= 3
                and parts[0] != parts[1]
                and max(int(parts[0]), int(parts[1])) <= 12
                and len(parts[0]) <= 2
            )
            return parsed, ambiguous
        except ValueError:
            continue
    return None, False


def clean_text(value: str | None, limit: int = 500) -> str | None:
    if value is None:
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text[:limit] if text else None
