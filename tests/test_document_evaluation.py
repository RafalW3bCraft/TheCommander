"""Evaluation harness, synthetic suite and reproducibility tests."""

import json

from commander.document_intelligence.evaluate import evaluate_cases, summarize
from commander.document_intelligence.synthetic import CATEGORY_COUNTS, generate_synthetic_suite


def test_synthetic_suite_has_required_categories_and_split():
    cases = generate_synthetic_suite()
    assert len(cases) == 60
    counts = {}
    for case in cases:
        counts[case.category] = counts.get(case.category, 0) + 1
    assert counts == CATEGORY_COUNTS
    assert sum(case.split == "dev" for case in cases) == 30
    assert sum(case.split == "heldout" for case in cases) == 30
    assert len({case.id for case in cases}) == 60
    assert all(case.id.startswith("case-") for case in cases)


def test_metrics_report_coverage_and_accuracy_together():
    cases = generate_synthetic_suite()
    rows = evaluate_cases(cases, "test_double", None)
    assert len(rows) == 180
    metrics = summarize(rows)
    assert set(metrics) == {
        "A_raw_single_pass",
        "B_focused_reread",
        "C_commander_verified",
    }
    for name, summary in metrics.items():
        assert summary["total"] == 60
        assert summary["accepted"] + summary["review_count"] + summary["abstain_count"] == 60
        assert summary["incorrect_accept_rate"] is not None
        assert summary["accepted_coverage"] is not None
        assert summary["missing_answer_detected"] == 10
        assert (
            summary["model_calls"]
            == {
                "A_raw_single_pass": 60,
                "B_focused_reread": 120,
                "C_commander_verified": 110,  # Ten cases have no first-pass candidate.
            }[name]
        )
    assert metrics["C_commander_verified"]["accepted_coverage"] < 1
    assert metrics["C_commander_verified"]["accepted_accuracy"] == 1.0


def test_test_double_cli_labels_fixture_results(tmp_path):
    from commander.document_intelligence.evaluate import main

    out = tmp_path / "fixture"
    main(["--suite", "synthetic", "--adapter", "test-double", "--out", str(out)])
    metrics = json.loads((out / "metrics.json").read_text())
    assert metrics["adapter_kind"] == "test_double"
    assert "not Patram model accuracy" in metrics["disclaimer"]
    pairs = metrics["paired_comparisons"]
    assert set(pairs) == {"dev", "heldout"}
    for split, comparisons in pairs.items():
        assert set(comparisons) == {"A_raw_single_pass", "B_focused_reread"}
        verified = metrics["baselines"]["C_commander_verified"]["per_split"][split]
        for method, counts in comparisons.items():
            assert counts["labelled_pairs"] == 30
            baseline = metrics["baselines"][method]["per_split"][split]
            assert baseline["incorrect_accept_count"] == (
                counts["wrong_held"] + counts["wrong_corrected"] + counts["wrong_retained"]
            )
            assert (
                verified["incorrect_accept_count"] == counts["wrong_retained"] + counts["new_wrong"]
            )
    assert "What changed on the same bills?" in (out / "report.md").read_text()
    assert (out / "predictions.jsonl").is_file()
    assert (out / "normalized.jsonl").is_file()
    assert (out / "failures.jsonl").is_file()
    assert (out / "manifest.json").is_file()
    assert "Test double only" in (out / "report.md").read_text()


def test_cord_loader_reads_exported_test_json(tmp_path):
    import json

    from PIL import Image

    from commander.document_intelligence.evaluate import load_cord_cases

    image_path = tmp_path / "receipt.png"
    Image.new("RGB", (100, 100), "white").save(image_path)
    (tmp_path / "test.json").write_text(
        json.dumps(
            [
                {
                    "image_path": "receipt.png",
                    "ground_truth": json.dumps({"gt_parse": {"total": {"total_price": "50.000"}}}),
                }
            ]
        )
    )
    cases = load_cord_cases(tmp_path)
    assert len(cases) == 1
    assert cases[0].category == "cord_v2_test_indonesian"
    assert str(cases[0].ground_truth_amount) == "50000"
    assert cases[0].ground_truth_currency == "IDR"


def test_directory_evaluation_supports_unlabeled_and_labeled_cases(tmp_path):
    from PIL import Image

    from commander.document_intelligence.evaluate import load_directory_cases

    docs = tmp_path / "docs"
    docs.mkdir()
    Image.new("RGB", (800, 600), "white").save(docs / "bill.png")
    Image.new("RGB", (800, 600), "white").save(docs / "missing.png")

    unlabeled = load_directory_cases(docs)
    assert len(unlabeled) == 2
    assert all(not case.labeled for case in unlabeled)
    rows = evaluate_cases(unlabeled, "test_double", None)
    summary = summarize(rows)["C_commander_verified"]
    assert summary["labeled_total"] == 0
    assert summary["unlabeled_count"] == 2
    assert summary["accepted_coverage"] is None
    assert summary["accepted_accuracy"] is None
    assert summary["incorrect_accept_rate"] is None

    labels = tmp_path / "labels.json"
    labels.write_text(
        json.dumps(
            {
                "bill.png": {"amount": "1298.00", "currency": "INR"},
                "missing.png": None,
            }
        )
    )
    labeled = load_directory_cases(docs, labels)
    assert [case.labeled for case in labeled] == [True, True]
    assert str(labeled[0].ground_truth_amount) == "1298.00"
    assert labeled[0].ground_truth_currency == "INR"
    assert labeled[1].ground_truth_amount is None
    rows_labeled = evaluate_cases(labeled, "test_double", None)
    summary_labeled = summarize(rows_labeled)["C_commander_verified"]
    assert summary_labeled["labeled_total"] == 2
    assert summary_labeled["unlabeled_count"] == 0
    assert summary_labeled["missing_answer_detected"] == 1


def test_directory_cli_prints_report_and_marks_custom_cases(tmp_path, capsys):
    from PIL import Image

    from commander.document_intelligence.evaluate import main

    docs = tmp_path / "docs"
    docs.mkdir()
    Image.new("RGB", (800, 600), "white").save(docs / "bill.png")
    out = tmp_path / "run"
    main(
        [
            "--suite",
            "directory",
            "--input-dir",
            str(docs),
            "--adapter",
            "test-double",
            "--out",
            str(out),
        ]
    )
    printed = capsys.readouterr().out
    assert "Document Intelligence Evaluation" in printed
    assert "Unlabeled cases are excluded" in printed
    metrics = json.loads((out / "metrics.json").read_text())
    assert metrics["baselines"]["C_commander_verified"]["unlabeled_count"] == 1
    assert '"source": "bill.png"' in (out / "predictions.jsonl").read_text()


def test_matched_comparisons_track_new_errors_and_lost_correct_accepts():
    from commander.document_intelligence.evaluate import paired_comparisons

    def readings(case, split, raw, focus, verified, labeled=True):
        return [
            dict(
                case_id=case,
                split=split,
                baseline=baseline,
                labeled=labeled,
                ground_truth="120" if labeled else None,
                ground_truth_currency="INR" if labeled else None,
                status="ACCEPT" if result in ("bad", "good") else result,
                incorrect_accept=result == "bad" and labeled,
                accepted_correct=result == "good" and labeled,
            )
            for baseline, result in zip(
                ["A_raw_single_pass", "B_focused_reread", "C_commander_verified"],
                [raw, focus, verified],
                strict=True,
            )
        ]

    rows = (
        readings("a", "heldout", "bad", "REVIEW", "REVIEW")
        + readings("b", "heldout", "good", "good", "ABSTAIN")
        + readings("c", "heldout", "REVIEW", "bad", "bad")
        + readings("d", "dev", "bad", "bad", "good")
        + readings("e", "test", "good", "good", "good", False)
    )
    pairs = paired_comparisons(rows[::-1])
    assert pairs["heldout"]["A_raw_single_pass"] == {
        "labelled_pairs": 3,
        "wrong_held": 1,
        "wrong_corrected": 0,
        "new_wrong": 1,
        "wrong_retained": 0,
        "correct_held": 1,
    }
    assert pairs["heldout"]["B_focused_reread"]["wrong_retained"] == 1
    assert pairs["dev"]["A_raw_single_pass"]["wrong_corrected"] == 1
    assert "test" not in pairs


def test_incomplete_or_mixed_method_records_cannot_enter_the_report():
    import pytest

    from commander.document_intelligence.evaluate import paired_comparisons

    row = dict(
        case_id="case",
        split="dev",
        baseline="A_raw_single_pass",
        labeled=True,
        ground_truth="100",
        ground_truth_currency="INR",
        status="REVIEW",
        incorrect_accept=False,
        accepted_correct=False,
    )
    b = dict(row, baseline="B_focused_reread")
    c = dict(row, baseline="C_commander_verified")
    for invalid in ([row, b], [row, b, c, b], [row, b, dict(c, ground_truth="99")]):
        with pytest.raises(ValueError):
            paired_comparisons(invalid)
