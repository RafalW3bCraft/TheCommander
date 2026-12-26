"""Reproducible evaluation CLI for BharatGen Track 3 baselines A/B/C."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import io
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from PIL import Image

from commander.document_intelligence.adapters import PatramAdapter, TestDoubleAdapter
from commander.document_intelligence.adapters.base import PatramResult
from commander.document_intelligence.adapters.patram_http import PatramHTTPAdapter
from commander.document_intelligence.contracts import PatramExtraction
from commander.document_intelligence.normalization import detect_currencies, parse_amount
from commander.document_intelligence.policy import decide
from commander.document_intelligence.preprocessing import (
    PageImage,
    assess_quality,
    focused_crop,
    render_pages,
)
from commander.document_intelligence.prompts import (
    FOCUSED_PROMPT,
    FOCUSED_PROMPT_VERSION,
    FULL_PROMPT,
    PROMPT_VERSION,
)
from commander.document_intelligence.synthetic import generate_synthetic_suite
from commander.document_intelligence.verification import verify_extraction
from commander.errors import DomainError


@dataclass
class EvalCase:
    id: str
    category: str
    split: str
    image_bytes: bytes
    media_type: str
    ground_truth_amount: Decimal | None
    ground_truth_currency: str | None
    scripted_full: dict | None = None
    scripted_focused: dict | None = None
    notes: str = ""
    labeled: bool = True
    source_name: str = ""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _normalized_value(result: PatramResult | None, currency: str | None = None):
    if result is None or result.parsed is None or result.parsed.abstain or not result.parsed.found:
        return None, currency, None
    parsed = parse_amount(
        result.parsed.grand_total, default_currency=result.parsed.currency or currency
    )
    return parsed.value, parsed.currency, parsed.minor_units


def _baseline_a(result: PatramResult) -> dict:
    if result.parse_error:
        return {"status": "REVIEW", "value": None, "currency": None, "reason": result.parse_error}
    parsed = result.parsed
    if parsed is None or parsed.abstain or not parsed.found or not parsed.grand_total:
        return {
            "status": "ABSTAIN",
            "value": None,
            "currency": parsed.currency if parsed else None,
            "reason": "Model abstained or did not find a total.",
        }
    value, currency, _ = _normalized_value(result)
    if value is None:
        return {
            "status": "REVIEW",
            "value": None,
            "currency": currency,
            "reason": "Model answer could not be normalized.",
        }
    return {
        "status": "ACCEPT",
        "value": str(value),
        "currency": currency,
        "reason": "Naive single-pass acceptance without verification.",
    }


def _baseline_b(full: PatramResult, focused: PatramResult | None) -> dict:
    if full.parse_error or (focused and focused.parse_error):
        return {"status": "REVIEW", "value": None, "currency": None, "reason": "Parse error."}
    full_value, full_currency, full_minor = _normalized_value(full)
    focused_value, focused_currency, focused_minor = _normalized_value(focused, full_currency)
    if full_value is None and focused_value is None:
        return {
            "status": "ABSTAIN",
            "value": None,
            "currency": full_currency,
            "reason": "No total found.",
        }
    if full_value is None or focused_value is None:
        return {
            "status": "REVIEW",
            "value": str(full_value) if full_value is not None else str(focused_value),
            "currency": full_currency or focused_currency,
            "reason": "Only one of the two readings found a total.",
        }
    same = full_minor == focused_minor and (
        not full_currency or not focused_currency or full_currency == focused_currency
    )
    return {
        "status": "ACCEPT" if same else "REVIEW",
        "value": str(full_value),
        "currency": full_currency,
        "reason": "Full and focused readings agree."
        if same
        else "Full and focused readings disagree.",
    }


def _baseline_c(full: PatramResult, focused: PatramResult | None, quality) -> dict:
    if full.parse_error:
        return {"status": "REVIEW", "value": None, "currency": None, "reason": full.parse_error}
    extraction = full.parsed or PatramExtraction(found=False, abstain=True, document_type="unknown")
    focused_extraction = focused.parsed if focused else None
    outcome = verify_extraction(extraction, focused_extraction, quality)
    if focused and focused.parse_error:
        from commander.document_intelligence.contracts import VerificationCheck

        outcome.checks.append(
            VerificationCheck(
                code="FOCUSED_PARSE_ERROR",
                status="warn",
                message=focused.parse_error,
            )
        )
    decision = decide(outcome)
    return {
        "status": decision.status,
        "value": decision.normalized_value,
        "currency": decision.currency,
        "reason": decision.reason,
    }


def _read_case(case: EvalCase, adapter: PatramAdapter | None, adapter_kind: str):
    if adapter_kind == "test_double":
        adapter = TestDoubleAdapter(
            default_full=case.scripted_full,
            default_focused=case.scripted_focused,
        )
    assert adapter is not None
    media_type = getattr(case, "media_type", "image/png")
    image = Image.open(io.BytesIO(case.image_bytes), formats=("PNG", "JPEG"))
    page = PageImage(1, media_type, case.image_bytes, image.width, image.height)
    full = adapter.read(case.image_bytes, media_type, FULL_PROMPT, "full")
    bbox = full.parsed.bbox if full.parsed else None
    crop_bytes, _ = focused_crop(page, bbox)
    focused = adapter.read(crop_bytes, "image/png", FOCUSED_PROMPT, "focused")
    quality = assess_quality(page)
    return full, focused, quality


def evaluate_cases(cases: list[EvalCase], adapter_kind: str, adapter: PatramAdapter | None):
    rows: list[dict[str, Any]] = []
    for case in cases:
        full, focused, quality = _read_case(case, adapter, adapter_kind)
        # B always uses the crop. C follows the production worker's early exit.
        verified_crop = focused if full.needs_focused_read else None
        baselines = {
            "A_raw_single_pass": _baseline_a(full),
            "B_focused_reread": _baseline_b(full, focused),
            "C_commander_verified": _baseline_c(full, verified_crop, quality),
        }
        labeled = getattr(case, "labeled", True)
        source_name = getattr(case, "source_name", "")
        for baseline, prediction in baselines.items():
            uses_crop = baseline == "B_focused_reread" or (
                baseline == "C_commander_verified" and verified_crop is not None
            )
            value = prediction["value"]
            gt = case.ground_truth_amount
            normalized_correct = False
            if not labeled:
                normalized_correct = False
            elif gt is None:
                normalized_correct = prediction["status"] == "ABSTAIN"
            elif value is not None:
                try:
                    normalized_correct = Decimal(value) == gt
                except InvalidOperation:
                    normalized_correct = False
            currency_ok = (
                not labeled
                or gt is None
                or not case.ground_truth_currency
                or prediction.get("currency") == case.ground_truth_currency
            )
            accepted = prediction["status"] == "ACCEPT"
            rows.append(
                {
                    "baseline": baseline,
                    "case_id": case.id,
                    "source": source_name,
                    "category": case.category,
                    "split": case.split,
                    "labeled": labeled,
                    "status": prediction["status"],
                    "normalized_value": value,
                    "currency": prediction.get("currency"),
                    "reason": prediction["reason"],
                    "ground_truth": str(gt) if gt is not None else None,
                    "ground_truth_currency": case.ground_truth_currency,
                    "normalized_correct": labeled and normalized_correct and currency_ok,
                    "accepted_correct": accepted and labeled and normalized_correct and currency_ok,
                    "incorrect_accept": accepted
                    and labeled
                    and not (normalized_correct and currency_ok),
                    "missing_detected": labeled
                    and gt is None
                    and prediction["status"] == "ABSTAIN",
                    "latency_ms": full.latency_ms + (focused.latency_ms if uses_crop else 0),
                    "model_calls": 2 if uses_crop else 1,
                    "adapter_kind": full.adapter_kind,
                    "model_id": full.model_id,
                    "model_revision": full.model_revision,
                }
            )
    return rows


def _summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(rows)
    labeled = [row for row in rows if row.get("labeled", True)]
    unlabeled = [row for row in rows if not row.get("labeled", True)]
    present = [row for row in labeled if row["ground_truth"] is not None]
    missing = [row for row in labeled if row["ground_truth"] is None]
    accepted = [row for row in rows if row["status"] == "ACCEPT"]
    accepted_labeled = [row for row in accepted if row.get("labeled", True)]
    accepted_correct = [row for row in accepted_labeled if row["accepted_correct"]]
    incorrect_accept = [row for row in accepted_labeled if row["incorrect_accept"]]
    latencies = [row["latency_ms"] for row in rows]
    ordered = sorted(latencies)
    p95 = ordered[min(len(ordered) - 1, (95 * len(ordered) - 1) // 100)] if ordered else 0
    return {
        "total": total,
        "labeled_total": len(labeled),
        "unlabeled_count": len(unlabeled),
        "unlabeled_rate": len(unlabeled) / total if total else None,
        "present_targets": len(present),
        "normalized_correct": sum(row["normalized_correct"] for row in labeled),
        "normalized_accuracy_present": (
            sum(row["normalized_correct"] for row in present) / len(present) if present else None
        ),
        "accepted": len(accepted),
        "accepted_labeled": len(accepted_labeled),
        "accepted_correct": len(accepted_correct),
        "accepted_accuracy": (
            len(accepted_correct) / len(accepted_labeled) if accepted_labeled else None
        ),
        "accepted_coverage": len(accepted_labeled) / len(labeled) if labeled else None,
        "incorrect_accept_count": len(incorrect_accept),
        "incorrect_accept_rate": (len(incorrect_accept) / len(labeled) if labeled else None),
        "review_count": sum(row["status"] == "REVIEW" for row in rows),
        "review_rate": sum(row["status"] == "REVIEW" for row in rows) / total if total else None,
        "abstain_count": sum(row["status"] == "ABSTAIN" for row in rows),
        "abstain_rate": sum(row["status"] == "ABSTAIN" for row in rows) / total if total else None,
        "missing_answer_detected": sum(row["missing_detected"] for row in missing),
        "missing_answer_detection_rate": (
            sum(row["missing_detected"] for row in missing) / len(missing) if missing else None
        ),
        "false_abstention_count": sum(row["status"] == "ABSTAIN" for row in present),
        "model_calls": sum(row["model_calls"] for row in rows),
        "latency_ms_median": statistics.median(latencies) if latencies else 0,
        "latency_ms_p95": p95,
        "latency_ms_max": max(latencies) if latencies else 0,
    }


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    result = {}
    for baseline in sorted({row["baseline"] for row in rows}):
        selected = [row for row in rows if row["baseline"] == baseline]
        summary = _summary(selected)
        summary["per_split"] = {
            split: _summary([row for row in selected if row["split"] == split])
            for split in sorted({row["split"] for row in selected})
        }
        summary["per_category"] = {
            category: _summary([row for row in selected if row["category"] == category])
            for category in sorted({row["category"] for row in selected})
        }
        result[baseline] = summary
    return result


def _git_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--verify", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def environment_info(adapter_kind: str, model_revision: str) -> dict[str, Any]:
    versions: dict[str, str | None] = {}
    for package in ("torch", "transformers", "vllm", "pillow", "pypdfium2"):
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = None
    gpu = None
    try:
        import torch

        if torch.cuda.is_available():
            gpu = {
                "name": torch.cuda.get_device_name(0),
                "memory_gb": round(torch.cuda.get_device_properties(0).total_memory / 1e9, 2),
            }
    except Exception:
        gpu = None
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "git_commit": _git_commit(),
        "python": sys.version,
        "platform": platform.platform(),
        "adapter_kind": adapter_kind,
        "model_id": "bharatgenai/Patram1.5-7B",
        "model_revision": model_revision,
        "prompt_versions": [PROMPT_VERSION, FOCUSED_PROMPT_VERSION],
        "packages": versions,
        "gpu": gpu,
    }


def _write_jsonl(path: Path, rows: list[dict[str, Any]]):
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def _rate(count: int, total: int) -> str:
    return f"{count / total:.1%} ({count}/{total})" if total else "N/A (0/0)"


def paired_comparisons(rows: list[dict[str, Any]]) -> dict[str, dict[str, dict[str, int]]]:
    """Compare C to each alternative on the same labelled documents within each split."""
    alternatives = ("A_raw_single_pass", "B_focused_reread")
    verified = "C_commander_verified"
    cases: dict[tuple[str, str], dict[str, dict[str, Any]]] = {}
    for row in rows:
        methods = cases.setdefault((row["split"], row["case_id"]), {})
        if row["baseline"] in methods:
            raise ValueError("Duplicate method for an evaluation case")
        methods[row["baseline"]] = row

    pairs: dict[str, dict[str, dict[str, int]]] = {}
    for (split, _), methods in cases.items():
        if set(methods) != {*alternatives, verified}:
            raise ValueError("Expected exactly one result per method for each case")
        current = methods[verified]
        for key in ("labeled", "ground_truth", "ground_truth_currency"):
            if any(row[key] != current[key] for row in methods.values()):
                raise ValueError("Inconsistent labels across methods for an evaluation case")
        if not current["labeled"]:
            continue
        held = current["status"] != "ACCEPT"
        for name in alternatives:
            other = methods[name]
            counts = pairs.setdefault(split, {}).setdefault(
                name,
                dict(
                    labelled_pairs=0,
                    wrong_held=0,
                    wrong_corrected=0,
                    new_wrong=0,
                    wrong_retained=0,
                    correct_held=0,
                ),
            )
            counts["labelled_pairs"] += 1
            if other["incorrect_accept"]:
                if held:
                    counts["wrong_held"] += 1
                elif current["accepted_correct"]:
                    counts["wrong_corrected"] += 1
                else:
                    counts["wrong_retained"] += 1
            elif current["incorrect_accept"]:
                counts["new_wrong"] += 1
            if other["accepted_correct"] and held:
                counts["correct_held"] += 1
    return pairs


def _report(
    metrics: dict[str, Any],
    env: dict[str, Any],
    adapter_kind: str,
    pairs: dict[str, dict[str, dict[str, int]]] | None = None,
) -> str:
    lines = [
        "# Document Intelligence Evaluation",
        "",
        f"Adapter: `{adapter_kind}`  ",
        f"Model: `{env['model_id']}` @ `{env['model_revision']}`  ",
        f"Commit: `{env['git_commit']}`  ",
        f"Generated: `{env['timestamp']}`",
        "",
    ]
    if adapter_kind == "test_double":
        lines.extend(
            [
                "> **Test double only.** These numbers verify harness behavior and are not Patram model accuracy.",
                "",
            ]
        )
    lines.extend(
        [
            "## Results by split",
            "",
            "| Split | Method | Accepted accuracy | Accepted coverage | Incorrect accepts | Review rate | Abstain rate | Reads |",
            "|---|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for name, data in metrics.items():
        for split, group in data["per_split"].items():
            accepted = group["accepted_labeled"]
            total = group["total"]
            lines.append(
                f"| {split} | {name} | {_rate(group['accepted_correct'], accepted)} | "
                f"{_rate(accepted, group['labeled_total'])} | {group['incorrect_accept_count']} | "
                f"{_rate(group['review_count'], total)} | {_rate(group['abstain_count'], total)} | "
                f"{group['model_calls']} |"
            )
    lines.extend(
        [
            "",
            "Accuracy measures correct answers among labelled accepts. Coverage measures labelled "
            "accepts among labelled cases. Review and abstention rates include all cases. N/A means "
            "the denominator is zero. Reads are per method. C shares B’s crop only when the first read returns a candidate.",
        ]
    )
    if pairs:
        lines.extend(
            [
                "",
                "## What changed on the same bills?",
                "",
                "Each row compares C with one baseline on labelled bills. Held means C requested "
                "review or abstained. Corrected means C accepted the right answer. New errors are "
                "wrong accepts by C on bills where the baseline made no wrong accept.",
                "",
                "| Split | Baseline | Bills | Wrong held | Wrong corrected | Still wrong | New errors | Correct held |",
                "|---|---|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for split, comparisons in sorted(pairs.items()):
            for method, counts in comparisons.items():
                lines.append(
                    f"| {split} | {method} | {counts['labelled_pairs']} | {counts['wrong_held']} | "
                    f"{counts['wrong_corrected']} | {counts['wrong_retained']} | "
                    f"{counts['new_wrong']} | {counts['correct_held']} |"
                )
    if any(data.get("unlabeled_count") for data in metrics.values()):
        lines.extend(
            [
                "",
                "> Unlabeled cases are excluded from accuracy and coverage denominators; "
                "routing counts (ACCEPT/REVIEW/ABSTAIN) still include them.",
            ]
        )
    lines.extend(
        [
            "",
            "All rates are accompanied by numerators and denominators in `metrics.json`. "
            "Accuracy is reported with coverage; refusing almost every document is not an improvement.",
            "",
        ]
    )
    return "\n".join(lines)


def _write_outputs(out_dir: Path, rows, metrics, env, adapter_kind: str, results_path: Path | None):
    pairs = paired_comparisons(rows)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(env, indent=2) + "\n")
    (out_dir / "environment.json").write_text(json.dumps(env, indent=2) + "\n")
    _write_jsonl(out_dir / "predictions.jsonl", rows)
    _write_jsonl(
        out_dir / "normalized.jsonl",
        [
            {k: row[k] for k in ("case_id", "baseline", "status", "normalized_value", "currency")}
            for row in rows
        ],
    )
    failures = [
        row
        for row in rows
        if row["status"] != "ACCEPT"
        or (row.get("labeled", True) and (row["incorrect_accept"] or not row["normalized_correct"]))
    ]
    _write_jsonl(out_dir / "failures.jsonl", failures)
    metrics_payload = {
        "disclaimer": (
            "Test double only; not Patram model accuracy."
            if adapter_kind == "test_double"
            else "Live Patram evaluation; inspect raw predictions and failure cases."
        ),
        "adapter_kind": adapter_kind,
        "baselines": metrics,
        "paired_comparisons": pairs,
    }
    (out_dir / "metrics.json").write_text(json.dumps(metrics_payload, indent=2) + "\n")
    report = _report(metrics, env, adapter_kind, pairs)
    (out_dir / "report.md").write_text(report)
    if results_path:
        if adapter_kind == "test_double":
            raise SystemExit("Refusing to write live RESULTS.md from the test double")
        results_path.write_text(report)
    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "files": {
            path.name: _sha256(path.read_bytes())
            for path in sorted(out_dir.iterdir())
            if path.is_file() and path.name != "manifest.json"
        },
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


# Eligible CORD v2 test rows at the revision in scripts/export_cord_test.py.
CORD_FINGERPRINT = "9ccd5262070e215e0711e2900bd96b79a1fbc7a9985eeec5d531d7649ec0a4f0"


def cord_fingerprint(cases: list[EvalCase]) -> str:
    """Bind the scored labels to the exact ordered RGB pixels, ignoring PNG compression."""
    records = []
    for case in cases:
        with Image.open(io.BytesIO(case.image_bytes), formats=("PNG",)) as image:
            records.append(
                [
                    case.id,
                    str(case.ground_truth_amount),
                    case.ground_truth_currency,
                    image.width,
                    image.height,
                    _sha256(image.tobytes()),
                ]
            )
    return _sha256(json.dumps(records, separators=(",", ":")).encode())


def verify_cord_cases(cases: list[EvalCase]) -> str:
    fingerprint = cord_fingerprint(cases)
    if fingerprint != CORD_FINGERPRINT:
        raise SystemExit("CORD fingerprint mismatch. Check the pinned export, labels and decoder.")
    return fingerprint


def load_cord_cases(cord_root: Path, limit: int | None = None) -> list[EvalCase]:
    """Load an explicitly exported CORD v2 test JSON/JSONL. Raw CORD is not bundled."""
    candidates = [cord_root / "test.json", cord_root / "test" / "test.json"]
    source = next((path for path in candidates if path.is_file()), None)
    if source is None:
        raise SystemExit(
            "CORD v2 is not bundled. Export the test split to test.json with image paths and ground_truth, "
            "then pass --cord-root. Report Indonesian receipt results separately."
        )
    if not source.resolve().is_relative_to(cord_root.resolve()):
        raise SystemExit("CORD manifest outside export directory")
    raw = json.loads(source.read_text())
    entries = raw if isinstance(raw, list) else raw.get("data", [])
    cases: list[EvalCase] = []
    for index, entry in enumerate(entries):
        if limit and len(cases) >= limit:
            break
        if not isinstance(entry, dict):
            continue
        ground = entry.get("ground_truth", entry.get("gt_parse", {}))
        if isinstance(ground, str):
            try:
                ground = json.loads(ground)
            except json.JSONDecodeError:
                continue
        total = (((ground or {}).get("gt_parse") or ground or {}).get("total") or {}).get(
            "total_price"
        )
        if total is None:
            continue
        total_text = str(total).strip()
        parsed = parse_amount(total_text, default_currency="IDR")
        amount = parsed.value
        image_ref = entry.get("image_path") or entry.get("image") or entry.get("file_name")
        if not image_ref:
            continue
        if amount is None or parsed.ambiguous or parsed.currency != "IDR":
            raise SystemExit(f"Invalid CORD amount at entry {index}")
        image_path = Path(image_ref)
        if not image_path.is_absolute():
            image_path = source.parent / image_path
        if not image_path.resolve().is_relative_to(cord_root.resolve()):
            raise SystemExit("CORD image path outside export directory")
        if not image_path.is_file():
            raise SystemExit(f"Missing CORD image at entry {index}")
        try:
            # Use the same decoding limits and metadata-free PNG as the document worker.
            data = render_pages(image_path.read_bytes(), "image/png", 1, 25_000_000)[0].data
        except (DomainError, OSError):
            raise SystemExit(f"Invalid CORD image at entry {index}") from None
        cases.append(
            EvalCase(
                id=f"cord-{index:05d}",
                category="cord_v2_test_indonesian",
                split="test",
                image_bytes=data,
                media_type="image/png",
                ground_truth_amount=amount,
                ground_truth_currency="IDR" if amount is not None else None,
                notes="CORD v2 test split; Indonesian receipts are reported separately.",
            )
        )
    return cases


def _parse_label(value: Any, name: str) -> tuple[Decimal | None, str | None]:
    if value is None:
        return None, None
    currency = None
    amount_value = value
    if isinstance(value, dict):
        if "amount" not in value:
            raise SystemExit(f"Missing amount key in label for {name}")
        amount_value = value["amount"]
        currency = value.get("currency")
        if currency is not None:
            if not isinstance(currency, str) or not re.fullmatch(r"[a-zA-Z]{3}", currency):
                raise SystemExit(f"Invalid currency label for {name}")
            currency = currency.upper()
        if amount_value is None:
            return None, currency
    if isinstance(amount_value, (int, float)):
        amount_value = str(amount_value)
    if not isinstance(amount_value, str):
        raise SystemExit(f"Invalid label for {name}: expected amount string/number, object or null")
    units = detect_currencies(amount_value)
    if len(units) > 1 or (units and currency and currency not in units):
        raise SystemExit(f"Contradictory currencies in label for {name}")
    parsed = parse_amount(amount_value, default_currency=currency)
    if parsed.value is None or parsed.ambiguous:
        raise SystemExit(f"Invalid amount label for {name}: {amount_value!r}")
    return parsed.value, parsed.currency


def load_directory_cases(
    input_dir: Path, labels_path: Path | None = None, limit: int | None = None
) -> list[EvalCase]:
    """Load judge-supplied documents from a directory; labels are optional."""
    if not input_dir.is_dir():
        raise SystemExit(f"--input-dir is not a directory: {input_dir}")
    labels: dict[str, Any] | None = None
    if labels_path is not None:
        raw_labels = json.loads(labels_path.read_text())
        if not isinstance(raw_labels, dict):
            raise SystemExit("--labels must be a JSON object keyed by filename or stem")
        labels = raw_labels
    supported = {".png", ".jpg", ".jpeg", ".pdf"}
    files = sorted(
        path
        for path in input_dir.iterdir()
        if not path.is_symlink() and path.is_file() and path.suffix.lower() in supported
    )
    cases: list[EvalCase] = []
    for index, path in enumerate(files):
        if limit and len(cases) >= limit:
            break
        data = path.read_bytes()
        media_type = (
            "application/pdf"
            if path.suffix.lower() == ".pdf"
            else ("image/png" if data.startswith(b"\x89PNG") else "image/jpeg")
        )
        page = render_pages(data, media_type, 1, 25_000_000)[0]
        labeled = labels is not None
        amount: Decimal | None = None
        currency: str | None = None
        if labels is not None:
            if path.name in labels:
                raw_label = labels[path.name]
            elif path.stem in labels:
                raw_label = labels[path.stem]
            else:
                labeled = False
                raw_label = None
            if labeled:
                amount, currency = _parse_label(raw_label, path.name)
        cases.append(
            EvalCase(
                id=f"dir-{index:04d}",
                category="custom_documents",
                split="test",
                image_bytes=page.data,
                media_type="image/png",
                ground_truth_amount=amount,
                ground_truth_currency=currency,
                notes="Judge/user-supplied document directory.",
                labeled=labeled,
                source_name=path.name,
            )
        )
    return cases


def validate_live_settings(base_url: str, revision: str, adapter: str, api_key: str) -> None:
    """Reject unsafe or incomplete configuration before sending images or bearer keys."""
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise SystemExit("PATRAM_MODEL_REVISION must pin a 40-character commit SHA")
    try:
        url = urlsplit(base_url)
        port = url.port
    except ValueError:
        raise SystemExit("Invalid PATRAM_BASE_URL") from None
    if (
        not url.hostname
        or url.username is not None
        or url.password is not None
        or url.query
        or url.fragment
        or port == 0
        or any(char.isspace() for char in base_url)
    ):
        raise SystemExit("Use a clean PATRAM_BASE_URL without credentials, query or fragment")
    if url.scheme != "https" and not (
        url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}
    ):
        raise SystemExit("Use HTTPS for a remote PATRAM_BASE_URL")
    if adapter == "transformers" and not api_key.strip():
        raise SystemExit("The private runtime requires PATRAM_API_KEY")


def build_live_adapter(args) -> PatramAdapter:
    base_url = args.patram_base_url or os.environ.get("PATRAM_BASE_URL", "")
    api_key = args.patram_api_key or os.environ.get("PATRAM_API_KEY", "")
    revision = args.model_revision or os.environ.get("PATRAM_MODEL_REVISION", "")
    validate_live_settings(base_url, revision, args.adapter, api_key)
    mode = "patram_vllm" if args.adapter == "vllm" else "patram_transformers"
    return PatramHTTPAdapter(
        mode=mode,
        base_url=base_url,
        model=args.model or "bharatgenai/Patram1.5-7B",
        revision=revision,
        api_key=api_key,
    )


def main(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(
        description="Evaluate BharatGen Document Intelligence baselines"
    )
    parser.add_argument(
        "--suite", choices=["synthetic", "cord", "all", "directory"], default="synthetic"
    )
    parser.add_argument("--split", choices=["dev", "heldout", "test", "all"], default="all")
    parser.add_argument(
        "--adapter", choices=["test-double", "vllm", "transformers"], default="test-double"
    )
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cord-root", type=Path)
    parser.add_argument(
        "--verify-cord", action="store_true", help="Require the complete pinned CORD test inputs"
    )
    parser.add_argument("--input-dir", type=Path)
    parser.add_argument("--labels", type=Path)
    parser.add_argument("--model", default="bharatgenai/Patram1.5-7B")
    parser.add_argument("--model-revision", default="")
    parser.add_argument("--patram-base-url", default="")
    parser.add_argument("--patram-api-key", default="")
    parser.add_argument("--results-path", type=Path)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--seed", type=int, default=20261221)
    args = parser.parse_args(argv)

    if args.verify_cord and (args.suite != "cord" or args.limit is not None):
        parser.error("--verify-cord requires --suite cord without --limit")
    if args.limit is not None and args.limit < 1:
        parser.error("limit must be positive")
    if args.suite == "all" and args.limit:
        parser.error("run each suite separately when using --limit")
    if args.suite in ("cord", "directory") and args.split not in ("all", "test"):
        parser.error("CORD and directory cases support only --split test or all")
    if args.suite == "synthetic" and args.split == "test":
        parser.error("Synthetic cases support only --split dev, heldout or all")
    adapter_kind = "test_double" if args.adapter == "test-double" else f"patram_{args.adapter}"
    adapter = None if adapter_kind == "test_double" else build_live_adapter(args)
    revision = (
        "test-double"
        if adapter_kind == "test_double"
        else (args.model_revision or os.environ.get("PATRAM_MODEL_REVISION", ""))
    )

    cases: list[EvalCase] = []
    if args.suite in ("synthetic", "all") and args.split != "test":
        synthetic = generate_synthetic_suite(args.seed)
        if args.split != "all":
            synthetic = [case for case in synthetic if case.split == args.split]
        cases.extend(
            EvalCase(
                id=case.id,
                category=case.category,
                split=case.split,
                image_bytes=case.image_bytes,
                media_type="image/png",
                ground_truth_amount=case.ground_truth_amount,
                ground_truth_currency=case.ground_truth_currency,
                scripted_full=case.scripted_full,
                scripted_focused=case.scripted_focused,
                notes=case.notes,
            )
            for case in synthetic
        )
    if args.suite in ("cord", "all") and args.split in ("all", "test"):
        if not args.cord_root:
            raise SystemExit("--cord-root is required for CORD v2 evaluation")
        cases.extend(load_cord_cases(args.cord_root, args.limit))
    if args.suite == "directory":
        if not args.input_dir:
            raise SystemExit("--input-dir is required for directory evaluation")
        cases.extend(load_directory_cases(args.input_dir, args.labels, args.limit))
    if args.limit and args.suite == "synthetic":
        cases = cases[: args.limit]
    if not cases:
        raise SystemExit("No evaluation cases selected")

    fingerprint = verify_cord_cases(cases) if args.verify_cord else None
    started = time.monotonic()
    rows = evaluate_cases(cases, adapter_kind, adapter)
    metrics = summarize(rows)
    env = environment_info(adapter_kind, revision)
    env["model_id"] = adapter.model_id if adapter else TestDoubleAdapter.model_id
    if fingerprint:
        env["cord_fingerprint"] = fingerprint
    env["suite"] = args.suite
    env["seed"] = args.seed
    env["split"] = args.split
    env["duration_seconds"] = round(time.monotonic() - started, 3)
    env["case_count"] = len(cases)
    _write_outputs(args.out, rows, metrics, env, adapter_kind, args.results_path)
    print((args.out / "report.md").read_text())
    print(
        json.dumps(
            {
                "adapter": adapter_kind,
                "cases": len(cases),
                "labeled_cases": sum(case.labeled for case in cases),
                "out": str(args.out),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
