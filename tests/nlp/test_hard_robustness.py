"""Frozen noise inputs keep the hard-suite gold untouched; descriptive result coverage is complete."""

import json
from pathlib import Path

import pandas as pd
import pytest

from financial_assistant.evaluation.challenge import digest
from financial_assistant.evaluation.hard_robustness import (
    STYLES,
    build_variants,
    freeze_variants,
    verify_surface,
)

ROOT = Path(__file__).resolve().parents[2]
QDIR = ROOT / "evaluation/questions/nlp_hard_v1"


def inputs():
    return (
        [
            json.loads(x)
            for x in (QDIR / "challenge.jsonl").read_text(encoding="utf-8").splitlines()
        ],
        json.loads((QDIR / "manifest.json").read_text(encoding="utf-8")),
    )


def test_exact_seven_conditions_and_all_items_are_reproducible():
    qs, m = inputs()
    variants = build_variants(qs)
    assert len(STYLES) == 7 and len(variants) == 840
    assert variants == build_variants(qs)
    assert len({(v["perturbation"], v["question_id"]) for v in variants}) == 840
    for style in STYLES:
        block = [v for v in variants if v["perturbation"] == style]
        assert len(block) == 120 and {v["question_id"] for v in block} == {
            q["question_id"] for q in qs
        }
    assert [v["question"] for v in variants if v["perturbation"] == "original"] == [
        q["question"] for q in qs
    ]
    assert "chat_style" in STYLES and "chat_style_typo" not in STYLES


@pytest.mark.parametrize(
    "original,changed",
    [
        ("HPG revenue >= 1000 in 2024Q1", "HPG revenue >= 1001 in 2024Q1"),
        ("HPG revenue >= 1000", "HPG revenue > 1000"),
        ("HPG revenue >= 1000", "HSG revenue >= 1000"),
    ],
)
def test_surface_guard_rejects_changed_number_operator_or_symbol(original, changed):
    with pytest.raises(ValueError):
        verify_surface(original, changed)


def test_surface_guard_accepts_case_changes():
    verify_surface("HPG CFO >= 1000 quý 1/2024", "hpg cfo >= 1000 quy 1/2024")


def test_noise_inputs_are_write_once(tmp_path):
    qs, m = inputs()
    folder = tmp_path / "noise"
    freeze_variants(folder, qs, m)
    freeze_variants(folder, qs, m)
    (folder / "questions.jsonl").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Frozen robustness inputs differ"):
        freeze_variants(folder, qs, m)


def test_gold_and_tracked_noise_hashes():
    qs, m = inputs()
    assert digest((QDIR / "ground_truth.jsonl").read_bytes()) == m["files"]["ground_truth.jsonl"]
    noise = json.loads((QDIR / "robustness/manifest.json").read_text(encoding="utf-8"))
    assert digest((QDIR / "robustness/questions.jsonl").read_bytes()) == noise["variants_sha256"]
    assert noise["ground_truth_sha256"] == m["files"]["ground_truth.jsonl"]
    assert noise["runs"] == 840


def test_report_matches_row_level_results_and_original_benchmark():
    folder = ROOT / "reports/benchmarks/nlp_hard_v1/robustness"
    s = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    rows = pd.read_csv(folder / "results.csv", encoding="utf-8-sig")
    assert len(rows) == 840 and s["runs"] == 840 and s["method"] == "rule_based"
    for block in s["results"]:
        r = rows.loc[rows.perturbation.eq(block["perturbation"])]
        assert len(r) == 120 and int(r.correct.sum()) == block["correct"]
        assert float(r.correct.mean()) == pytest.approx(block["accuracy"])
    previous = json.loads((folder.parent / "summary.json").read_text(encoding="utf-8"))
    assert s["results"][0]["accuracy"] == previous["methods"]["rule_based"]["overall_accuracy"]


def test_evaluation_api_serves_noise_report(monkeypatch):
    import importlib.util
    from types import SimpleNamespace

    from fastapi.testclient import TestClient

    spec = importlib.util.spec_from_file_location("hard_noise_api_test", ROOT / "app/server.py")
    web = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(web)
    monkeypatch.setattr(
        web,
        "fa",
        lambda: SimpleNamespace(
            config={"benchmark_version": "unused"}, risk=SimpleNamespace(config=None)
        ),
    )
    response = TestClient(web.app).get("/api/evaluation")
    assert response.status_code == 200
    summary = response.json()["hard_robustness"]
    assert summary["runs"] == 840 and len(summary["results"]) == 7
