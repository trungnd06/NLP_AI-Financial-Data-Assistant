"""Benchmark selection and resumable Gemini evaluation safety, entirely offline."""

import json
from pathlib import Path
import shutil
from types import SimpleNamespace

import pandas as pd
import pytest

from financial_assistant.evaluation.benchmark_scoring import read_jsonl
from financial_assistant.evaluation.benchmark import VERSION, selected_sources, freeze
from financial_assistant.evaluation.benchmark_scoring import normalize_period, score
from financial_assistant.evaluation.challenge import digest
from financial_assistant.evaluation.llm_progress import (
    Ledger,
    MeasuredClient,
    ProviderUnavailable,
    ModelOutputError,
    summarize_progress,
)
from financial_assistant.nlp.llm import LLMReply
from financial_assistant.execution.runner import encode_value

ROOT = Path(__file__).resolve().parents[2]


def test_benchmark_freeze_preserves_inputs_and_rejects_changes(tmp_path):
    source = ROOT / "evaluation/questions/benchmark"
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    for name in [*manifest["sources"], "evaluation/questions/nlp_hard_v1/manifest.json"]:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    _, _, generated = freeze(tmp_path)
    assert generated == manifest
    freeze(tmp_path)
    folder = tmp_path / "evaluation/questions/benchmark"
    for name, sha in manifest["files"].items():
        assert digest((folder / name).read_bytes()) == sha
    (folder / "questions.jsonl").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Frozen benchmark differs"):
        freeze(tmp_path)


def test_named_values_and_period_normalization_remain_strict():
    assert normalize_period("Quý 2024Q1") == "quý 1/2024"
    q = {
        "expected_action": "execute",
        "answer_spec": {"kind": "table", "keys": [], "values": ["company_value", "industry_mean"]},
    }
    value = pd.DataFrame({"company_value": [12.0], "industry_mean": [15.0]})
    truth = {"result": encode_value(value)}
    assert score(q, truth, "execute", value)[0]
    assert not score(q, truth, "execute", value.rename(columns={"company_value": "arbitrary"}))[0]
    assert not score(
        q, truth, "execute", pd.DataFrame({"company_value": [15.0], "industry_mean": [12.0]})
    )[0]


def test_api_serves_benchmark_and_comparison(monkeypatch):
    import importlib.util
    from fastapi.testclient import TestClient

    spec = importlib.util.spec_from_file_location("benchmark_api_test", ROOT / "app/server.py")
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
    data = response.json()
    assert data["benchmark"]["version"] == "benchmark"
    assert data["benchmark_gemini"]["version"] == "benchmark"
    rows = data["benchmark_comparison"]["results"]
    assert len(rows) == 7
    saved = json.loads(
        (ROOT / "reports/benchmark/gemini_llm_full/comparison.summary.json").read_text(
            encoding="utf-8"
        )
    )
    assert rows == saved["results"]
    assert all(
        r["gemini_source"] in ("local_checkpoint", "user_reported_other_machine") for r in rows
    )
    assert all(
        r["gemini_correct"] is None
        for r in rows
        if r["gemini_source"] == "user_reported_other_machine"
    )
    assert all(
        key not in data
        for key in ("balanced_benchmark", "balanced_benchmark_v2", "balanced_gemini_v2")
    )
    assert data["hard_benchmark"]["version"] == "nlp_hard_v1"


def test_recorded_checkpoint_contract_is_preserved():
    folder = ROOT / "reports/benchmark/gemini_llm_full"
    manifest = json.loads((folder / "run_manifest.json").read_text(encoding="utf-8"))
    signature = digest(
        json.dumps(manifest["contract"], sort_keys=True, ensure_ascii=False).encode("utf-8")
    )
    rows = read_jsonl(folder / "checkpoint.jsonl")
    assert signature == manifest["signature"]
    assert all(r["run_signature"] == signature for r in rows)


def test_benchmark_selection_uses_types_and_ids_not_correctness():
    groups = selected_sources(ROOT)
    assert [(level, len(qs)) for level, _, qs in groups] == [
        ("core", 60),
        ("core", 30),
        ("compositional", 30),
    ]
    full_dev = read_jsonl(ROOT / "evaluation/questions/nlp_bench_v2/dev.jsonl")
    chosen = {q["question_id"] for q in groups[1][2]}
    for i, kind in enumerate(sorted({q["query_type"] for q in full_dev})):
        pool = sorted(
            (q for q in full_dev if q["query_type"] == kind), key=lambda q: q["question_id"]
        )
        assert chosen.intersection(q["question_id"] for q in pool) == {
            q["question_id"] for q in pool[: 2 if i % 2 == 0 else 1]
        }
    assert len({q["template_family_id"] for q in groups[2][2]}) == 10
    assert all(q["question_id"].endswith(("_01", "_03", "_05")) for q in groups[2][2])


def test_benchmark_hashes_and_no_fewshot_id_overlap():
    folder = ROOT / f"evaluation/questions/{VERSION}"
    m = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert m["by_level"] == {"core": 90, "compositional": 30}
    for name, sha in m["files"].items():
        assert digest((folder / name).read_bytes()) == sha
    qs = read_jsonl(folder / "questions.jsonl")
    examples = read_jsonl(ROOT / "evaluation/questions/nlp_bench_v2/examples.jsonl")
    assert not {q["source_question_id"] for q in qs}.intersection(
        q["question_id"] for q in examples
    )
    assert all(q["split"] == "calibration" for q in qs)


def test_benchmark_rule_rows_are_actual_scores_not_a_target():
    folder = ROOT / "reports/benchmark"
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    rows = pd.read_csv(folder / "results.csv", encoding="utf-8-sig")
    assert len(rows) == 840
    for b in summary["results"]:
        r = rows.loc[rows.perturbation.eq(b["perturbation"])]
        assert len(r) == 120 and r.correct.mean() == pytest.approx(b["accuracy"])
        for level, n in [("core", 90), ("compositional", 30)]:
            part = r.loc[r.level.eq(level)]
            assert len(part) == n and part.correct.mean() == pytest.approx(
                b["by_level"][level]["accuracy"]
            )


def variants():
    return [
        {"question_id": q, "perturbation": p, "question": q + " " + p}
        for p in ("original", "typo")
        for q in ("a", "b")
    ]


def row(v, correct=True):
    return {
        **v,
        "level": "core" if v["question_id"] == "a" else "compositional",
        "correct": correct,
    }


def test_ledger_resumes_without_repeating_completed_items(tmp_path):
    vs = variants()
    l = Ledger(tmp_path, {"model": "fake"}, vs)
    l.append(row(vs[0]))
    l.append(row(vs[1], False))
    resumed = Ledger(tmp_path, {"model": "fake"}, vs)
    assert len(resumed.rows) == 2 and len(resumed.done) == 2
    resumed.append(row(vs[2]))
    assert len(Ledger(tmp_path, {"model": "fake"}, vs).rows) == 3
    with pytest.raises(ValueError, match="duplicate"):
        resumed.append(row(vs[0]))


def test_ledger_refuses_changed_contract_or_question(tmp_path):
    vs = variants()
    l = Ledger(tmp_path, {"model": "fake"}, vs)
    with pytest.raises(ValueError, match="changed input"):
        l.append({**row(vs[0]), "question": "different"})
    with pytest.raises(ValueError, match="contract/source/model differs"):
        Ledger(tmp_path, {"model": "different"}, vs)


def test_ledger_recovers_last_partial_write(tmp_path):
    vs = variants()
    l = Ledger(tmp_path, {"model": "fake"}, vs)
    l.append(row(vs[0]))
    with l.path.open("ab") as f:
        f.write(b'{"question_id":')
    resumed = Ledger(tmp_path, {"model": "fake"}, vs)
    assert len(resumed.rows) == 1
    resumed.append(row(vs[1]))
    assert len(Ledger(tmp_path, {"model": "fake"}, vs).rows) == 2


def test_incomplete_run_does_not_publish_full_accuracy():
    vs = variants()
    levels = {"core": 1, "compositional": 1}
    one = summarize_progress([row(vs[0])], vs, levels, "blocked")
    assert one["status"] == "blocked" and one["overall_accuracy"] is None and not one["completed"]
    assert one["results"][0]["accuracy"] is None and one["results"][0]["partial_accuracy"] == 1
    assert one["results"][1]["completed"] == 0
    two = summarize_progress([row(vs[0]), row(vs[1], False)], vs, levels, "running")
    assert two["results"][0]["accuracy"] == 0.5 and two["overall_accuracy"] is None
    full = summarize_progress([row(v) for v in vs], vs, levels, "running")
    assert full["completed"] and full["status"] == "completed" and full["overall_accuracy"] == 1


def client(reply):
    return MeasuredClient(SimpleNamespace(model="fake", complete_json=lambda s, m: reply))


def test_provider_failure_is_distinct_from_bad_model_output():
    with pytest.raises(ProviderUnavailable):
        client(LLMReply(False, error="Lỗi Gemini API 429.")).complete_json("", [])
    with pytest.raises(ModelOutputError):
        client(LLMReply(False, error="Phản hồi không phải JSON hợp lệ.")).complete_json("", [])
    with pytest.raises(ModelOutputError):
        client(LLMReply(True, data=[])).complete_json("", [])
    bad_code = {
        "action": "execute",
        "code": "import os",
        "assumptions": [],
        "message": "",
        "understood": "",
    }
    # Valid structured model output still reaches the existing sandbox to be scored as a model failure.
    assert client(LLMReply(True, data=bad_code)).complete_json("", []).data == bad_code


def test_model_call_metadata_counts_cache_and_tokens():
    c = client(
        LLMReply(
            True,
            data={"action": "explain", "message": "ok"},
            input_tokens=10,
            output_tokens=3,
            model="actual-fake",
            cached=True,
        )
    )
    c.complete_json("", [])
    c.complete_json("", [])
    assert (c.calls, c.cached_calls, c.input_tokens, c.output_tokens) == (2, 2, 20, 6)
    assert c.models == {"actual-fake"}
    c.begin()
    assert c.calls == c.input_tokens == 0 and not c.models


def test_cache_only_skips_missing_entry_before_waiting_or_network(tmp_path):
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "cache_only_gemini_cli_test", ROOT / "scripts/evaluate_gemini.py"
    )
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    calls = []
    path = tmp_path / "not-present.json"
    fake = SimpleNamespace(
        model="fake",
        _body=lambda s, m: {},
        _cache_path=lambda b: path,
        complete_json=lambda s, m: calls.append("called"),
    )
    with pytest.raises(cli.CacheMiss):
        cli.CachedOnlyClient(fake).complete_json("system", [])
    assert calls == []
    path.write_text("{}", encoding="utf-8")
    cli.CachedOnlyClient(fake).complete_json("system", [])
    assert calls == ["called"]
    with pytest.raises(cli.CacheMiss):
        cli.forbid_network({}, "fake-not-real-key")


def test_saved_gemini_progress_has_no_full_score_for_missing_inputs():
    folder = ROOT / "reports/benchmark/gemini_llm_full"
    if not (folder / "summary.json").exists():
        pytest.skip("No local model run")
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    rows = read_jsonl(folder / "checkpoint.jsonl")
    assert len(rows) == summary["completed_runs"]
    assert len({(r["question_id"], r["perturbation"]) for r in rows}) == len(rows)
    if not summary["completed"]:
        assert summary["overall_accuracy"] is None
    for block in summary["results"]:
        group = [r for r in rows if r["perturbation"] == block["perturbation"]]
        assert (
            len(group) == block["completed"]
            and sum(r["correct"] for r in group) == block["correct"]
        )
        if block["complete"]:
            assert len(group) == 120 and block["accuracy"] == pytest.approx(
                sum(r["correct"] for r in group) / 120
            )
        else:
            assert block["accuracy"] is None
