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
    for summary in metrics.values():
        assert summary["total"] == 60
        assert summary["accepted"] + summary["review_count"] + summary["abstain_count"] == 60
        assert summary["incorrect_accept_rate"] is not None
        assert summary["accepted_coverage"] is not None
        assert summary["missing_answer_detected"] == 10
        assert summary["model_calls"] == 120
    assert metrics["C_commander_verified"]["accepted_coverage"] < 1
    assert metrics["C_commander_verified"]["accepted_accuracy"] == 1.0


def test_test_double_cli_labels_fixture_results(tmp_path):
    from commander.document_intelligence.evaluate import main

    out = tmp_path / "fixture"
    main(["--suite", "synthetic", "--adapter", "test-double", "--out", str(out)])
    metrics = json.loads((out / "metrics.json").read_text())
    assert metrics["adapter_kind"] == "test_double"
    assert "not Patram model accuracy" in metrics["disclaimer"]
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
