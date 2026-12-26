"""Deterministic 60-document synthetic Indian bill stress suite.

Ground truth is stored only in this generator and the evaluation harness. The
image filenames are opaque case IDs and never encode the answer.
"""

from __future__ import annotations

import io
import random
from dataclasses import dataclass
from decimal import Decimal

from PIL import Image, ImageDraw, ImageFilter


@dataclass
class SyntheticCase:
    id: str
    category: str
    split: str
    image_bytes: bytes
    ground_truth_amount: Decimal | None
    ground_truth_currency: str | None
    scripted_full: dict
    scripted_focused: dict
    notes: str = ""


CATEGORY_COUNTS = {
    "clean_supplier_bills": 20,
    "blurred_and_skewed": 10,
    "confusing_totals_and_discounts": 10,
    "missing_or_unreadable_totals": 10,
    "inconsistent_amounts": 10,
}


def _render_bill(lines: list[str], *, blur: float = 0.0, rotate: float = 0.0) -> bytes:
    image = Image.new("RGB", (900, 620), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 899, 70), fill="black")
    draw.rectangle((0, 560, 899, 619), fill="black")
    y = 24
    for index, line in enumerate(lines):
        color = "white" if index == 0 else "black"
        draw.text((35, y), line, fill=color, font_size=20)
        y = 98 if index == 0 else y + 42
    if blur:
        image = image.filter(ImageFilter.GaussianBlur(radius=blur))
    if rotate:
        image = image.rotate(rotate, expand=False, fillcolor="white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _amount_lines(
    *,
    supplier: str,
    invoice_no: str,
    date: str,
    subtotal: Decimal,
    tax: Decimal,
    grand: Decimal,
    discount: Decimal | None = None,
    cash: Decimal | None = None,
    change: Decimal | None = None,
    extra_total_label: str | None = None,
) -> list[str]:
    lines = [
        f"{supplier} - FICTIONAL SUPPLIER BILL",
        f"Invoice No: {invoice_no}    Date: {date}",
        "Repair parts and workshop consumables",
        f"Subtotal: Rs {subtotal:,.2f}",
    ]
    if discount is not None:
        lines.append(f"Discount: Rs {discount:,.2f}")
    lines.extend(
        [
            f"GST (18%): Rs {tax:,.2f}",
            f"GRAND TOTAL: Rs {grand:,.2f}",
        ]
    )
    if cash is not None and change is not None:
        lines.extend([f"Cash Tendered: Rs {cash:,.2f}", f"Change: Rs {change:,.2f}"])
    if extra_total_label:
        lines.append(f"FINAL TOTAL: Rs {extra_total_label}")
    return lines


def _full_payload(
    *,
    supplier: str,
    invoice_no: str,
    date: str,
    subtotal: Decimal,
    tax: Decimal,
    grand: Decimal,
    discount: Decimal | None = None,
    cash: Decimal | None = None,
    change: Decimal | None = None,
    found: bool = True,
    abstain: bool = False,
    evidence: str | None = None,
    extra_line_total: Decimal | None = None,
) -> dict:
    line_total = subtotal if extra_line_total is None else extra_line_total
    return {
        "found": found,
        "abstain": abstain,
        "document_type": "supplier_bill",
        "supplier_name": supplier,
        "invoice_number": invoice_no,
        "invoice_date": date,
        "currency": "INR",
        "line_items": [
            {
                "description": "Fictional repair part",
                "quantity": "1",
                "unit_price": str(subtotal),
                "line_total": str(line_total),
            }
        ],
        "subtotal": str(subtotal),
        "discount": str(discount) if discount is not None else None,
        "taxes": [{"label": "GST", "rate": "18%", "amount": str(tax)}],
        "additional_charges": None,
        "round_off": None,
        "grand_total": str(grand) if found and not abstain else None,
        "cash_tendered": str(cash) if cash is not None else None,
        "change": str(change) if change is not None else None,
        "payment_info": None,
        "final_total_label": "GRAND TOTAL" if found and not abstain else None,
        "evidence_text": evidence
        or (f"GRAND TOTAL: Rs {grand:,.2f}" if found and not abstain else "Total not visible"),
        "bbox": {"x0": 0.03, "y0": 0.46, "x1": 0.75, "y1": 0.60} if found and not abstain else None,
        "notes": None,
    }


def _focused_payload(full: dict) -> dict:
    return {
        "found": full["found"],
        "abstain": full["abstain"],
        "document_type": full["document_type"],
        "currency": full["currency"],
        "grand_total": full["grand_total"],
        "final_total_label": full["final_total_label"],
        "evidence_text": full["evidence_text"],
        "bbox": full["bbox"],
    }


def generate_synthetic_suite(seed: int = 20261221) -> list[SyntheticCase]:
    rng = random.Random(seed)
    cases: list[SyntheticCase] = []
    index = 0
    for category, count in CATEGORY_COUNTS.items():
        for position in range(count):
            index += 1
            split = "dev" if position < count // 2 else "heldout"
            supplier = f"Fictional Motors {rng.randint(10, 99)}"
            invoice_no = f"INV-{index:04d}"
            date = f"2026-12-{(position % 20) + 1:02d}"
            base = Decimal(rng.randint(800, 4200))
            subtotal = base
            tax = (subtotal * Decimal("0.18")).quantize(Decimal("0.01"))
            grand: Decimal | None = subtotal + tax
            discount: Decimal | None = None
            cash: Decimal | None = None
            change: Decimal | None = None
            extra_total_label = None
            found = True
            abstain = False
            evidence = None
            extra_line_total: Decimal | None = None
            blur = 0.0
            rotate = 0.0
            notes = ""

            if category == "blurred_and_skewed":
                blur = 2.2 if position % 2 == 0 else 0.0
                rotate = 7.0 if position % 2 else 0.0
                notes = "Blurred or skewed document; reliability may require review."
            elif category == "confusing_totals_and_discounts":
                discount = (subtotal * Decimal("0.05")).quantize(Decimal("0.01"))
                grand = subtotal - discount + tax
                cash = (grand + Decimal("100")).quantize(Decimal("0.01"))
                change = (cash - grand).quantize(Decimal("0.01"))
                if position >= count // 2:
                    extra_total_label = f"{(grand + Decimal('50')):,.2f}"
                    evidence = (
                        f"GRAND TOTAL: Rs {grand:,.2f}\n"
                        f"FINAL TOTAL: Rs {(grand + Decimal('50')):,.2f}"
                    )
                    notes = "Two conflicting final-total labels are printed."
            elif category == "missing_or_unreadable_totals":
                found = position < 5
                abstain = position >= 5
                grand = None
                evidence = "Total not visible" if not abstain else "Unreadable total"
                notes = "Target total is absent or unreadable."
            elif category == "inconsistent_amounts":
                extra_line_total = subtotal + Decimal("125.00")
                notes = "Printed line total disagrees with subtotal and grand total."

            lines = _amount_lines(
                supplier=supplier,
                invoice_no=invoice_no,
                date=date,
                subtotal=subtotal,
                tax=tax,
                grand=grand if grand is not None else Decimal("0.00"),
                discount=discount,
                cash=cash,
                change=change,
                extra_total_label=extra_total_label,
            )
            if category == "missing_or_unreadable_totals":
                lines = [line for line in lines if "GRAND TOTAL" not in line]
                if abstain:
                    lines.append("GRAND TOTAL: [illegible]")
            line_total = subtotal if extra_line_total is None else extra_line_total
            lines[2] = (
                f"Fictional repair part    1 x Rs {subtotal:,.2f}    Line total: Rs {line_total:,.2f}"
            )
            image_bytes = _render_bill(lines, blur=blur, rotate=rotate)
            full = _full_payload(
                supplier=supplier,
                invoice_no=invoice_no,
                date=date,
                subtotal=subtotal,
                tax=tax,
                grand=grand if grand is not None else Decimal("0.00"),
                discount=discount,
                cash=cash,
                change=change,
                found=found,
                abstain=abstain,
                evidence=evidence,
                extra_line_total=extra_line_total,
            )
            if grand is None:
                full["grand_total"] = None
            focused = _focused_payload(full)
            cases.append(
                SyntheticCase(
                    id=f"case-{index:04d}",
                    category=category,
                    split=split,
                    image_bytes=image_bytes,
                    ground_truth_amount=grand,
                    ground_truth_currency="INR" if grand is not None else None,
                    scripted_full=full,
                    scripted_focused=focused,
                    notes=notes,
                )
            )
    assert len(cases) == 60
    return cases
