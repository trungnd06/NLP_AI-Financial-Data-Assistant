"""Calibration suite provenance and scoring, without asserting a target success percentage."""

import importlib.util
from pathlib import Path
import shutil
from types import SimpleNamespace

import pandas as pd
import pytest

from financial_assistant.evaluation.balanced import (
    VERSION,
    freeze,
    read_jsonl,
    normalize_period,
    score,
)
from financial_assistant.evaluation.challenge import digest
from financial_assistant.execution.runner import encode_value

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / f"evaluation/questions/{VERSION}"


def test_selection_uses_complete_source_groups_not_correctness():
    qs = read_jsonl(FOLDER / "questions.jsonl")
    basic = read_jsonl(ROOT / "evaluation/questions/nlp_bench_v2/test.jsonl")
    hard = read_jsonl(ROOT / "evaluation/questions/nlp_hard_v1/challenge.jsonl")
    assert len(qs) == 120 and len({q["question_id"] for q in qs}) == 120
    assert {q["source_question_id"] for q in qs if q["level"] == "core"} == {
        q["question_id"] for q in basic
    }
    assert {q["source_question_id"] for q in qs if q["level"] == "compositional"} == {
        q["question_id"] for q in hard if q["track"] == "supported"
    }
    assert all(q["split"] == "calibration" for q in qs)


def test_period_normalization_does_not_duplicate_quarter_word():
    assert normalize_period("Quý 2024Q1") == "quý 1/2024"
    assert normalize_period("2025Q3") == "quý 3/2025"
    assert normalize_period("quý 4/2024") == "quý 4/2024"


def test_gold_preserved_for_each_source_question():
    pools = {
        "nlp_bench_v2": {
            q["question_id"]: q
            for q in read_jsonl(ROOT / "evaluation/ground_truth/nlp_bench_v2/ground_truth.jsonl")
        },
        "nlp_hard_v1": {
            q["question_id"]: q
            for q in read_jsonl(ROOT / "evaluation/questions/nlp_hard_v1/ground_truth.jsonl")
        },
    }
    truths = {q["question_id"]: q for q in read_jsonl(FOLDER / "ground_truth.jsonl")}
    for q in read_jsonl(FOLDER / "questions.jsonl"):
        old = pools[q["source_suite"]][q["source_question_id"]]
        assert truths[q["question_id"]]["result"] == old["result"]
        assert q["expected_action"] == old["expected_action"]


def test_freeze_write_once_and_hashes(tmp_path):
    files = [
        "evaluation/questions/nlp_bench_v2/test.jsonl",
        "evaluation/ground_truth/nlp_bench_v2/ground_truth.jsonl",
        "evaluation/questions/nlp_hard_v1/challenge.jsonl",
        "evaluation/questions/nlp_hard_v1/ground_truth.jsonl",
        "evaluation/questions/nlp_hard_v1/manifest.json",
    ]
    for file in files:
        p = tmp_path / file
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / file, p)
    qs, truths, m = freeze(tmp_path)
    assert m["unique_question_texts"] == len({q["question"] for q in qs})
    freeze(tmp_path)
    folder = tmp_path / f"evaluation/questions/{VERSION}"
    for name, sha in m["files"].items():
        assert digest((folder / name).read_bytes()) == sha
    (folder / "questions.jsonl").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Frozen balanced suite differs"):
        freeze(tmp_path)


def test_named_values_without_keys_are_scored_strictly():
    q = {
        "expected_action": "execute",
        "answer_spec": {"kind": "table", "keys": [], "values": ["company_value", "industry_mean"]},
    }
    v = pd.DataFrame({"company_value": [12.0], "industry_mean": [15.0]})
    truth = {"result": encode_value(v)}
    assert score(q, truth, "execute", v)[0]
    assert not score(q, truth, "execute", v.rename(columns={"company_value": "arbitrary"}))[0]
    assert not score(
        q, truth, "execute", pd.DataFrame({"company_value": [15.0], "industry_mean": [12.0]})
    )[0]
    assert not score(q, truth, "clarify", None)[0]


def test_api_serves_calibration_under_separate_name(monkeypatch):
    from fastapi.testclient import TestClient

    spec = importlib.util.spec_from_file_location("balanced_api_test", ROOT / "app/server.py")
    web = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(web)
    monkeypatch.setattr(
        web,
        "fa",
        lambda: SimpleNamespace(
            config={"benchmark_version": "unused"}, risk=SimpleNamespace(config=None)
        ),
    )
    data = TestClient(web.app).get("/api/evaluation").json()
    assert "balanced_benchmark" not in data
    assert data["benchmark"]["version"] == "benchmark"
    assert data["benchmark_gemini"]["version"] == "benchmark"
    assert data["hard_benchmark"]["version"] == "nlp_hard_v1"
