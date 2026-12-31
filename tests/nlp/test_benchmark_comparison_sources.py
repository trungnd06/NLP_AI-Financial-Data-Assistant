"""Completed predictions take precedence over unverified aggregate percentages."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "benchmark_comparison_plot", ROOT / "scripts/plot_benchmark_comparison.py"
)
plotter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plotter)


def reports():
    contract = dict(
        version="benchmark", questions_sha256="q", ground_truth_sha256="g", variants_sha256="v"
    )
    rule = {
        **contract,
        "results": [
            dict(perturbation=style, questions=120, correct=96, accuracy=0.8)
            for style in plotter.STYLES
        ],
    }
    gemini = {
        **contract,
        "method": "llm_full",
        "results": [
            dict(perturbation=style, complete=True, correct=110, accuracy=110 / 120)
            for style in plotter.STYLES
        ],
    }
    external = dict(
        version="benchmark",
        method="llm_full",
        source="user_reported_other_machine",
        results=[dict(perturbation=style, accuracy_percent=99.1) for style in plotter.STYLES],
    )
    return rule, gemini, external


def test_measured_completed_results_supersede_external_percentages():
    rows = plotter.comparison_rows(*reports())
    assert all(r["gemini_source"] == "local_checkpoint" for r in rows)
    assert all(r["gemini_correct"] == 110 for r in rows)
    assert all(r["gemini_accuracy_percent"] == pytest.approx(110 / 120 * 100) for r in rows)


def test_pending_style_preserves_external_provenance_without_fake_counts():
    rule, gemini, external = reports()
    gemini["results"][-1].update(complete=False, accuracy=None, correct=50)
    rows = plotter.comparison_rows(rule, gemini, external)
    assert rows[-1]["gemini_source"] == "user_reported_other_machine"
    assert rows[-1]["gemini_accuracy_percent"] == 99.1
    assert rows[-1]["gemini_correct"] is None
    assert all(r["gemini_source"] == "local_checkpoint" for r in rows[:-1])


def test_pending_style_without_external_result_is_not_filled_in():
    rule, gemini, external = reports()
    gemini["results"][-1].update(complete=False, accuracy=None)
    external["results"] = []
    with pytest.raises(ValueError, match="No completed or externally reported score"):
        plotter.comparison_rows(rule, gemini, external)


def test_changed_gold_cannot_be_compared():
    rule, gemini, external = reports()
    gemini["ground_truth_sha256"] = "changed"
    with pytest.raises(ValueError, match="comparison differs: ground_truth_sha256"):
        plotter.comparison_rows(rule, gemini, external)
