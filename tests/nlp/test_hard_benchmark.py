"""Reference and judge correctness, independent of whether the current model passes the suite."""

from collections import Counter
import json
from pathlib import Path

import pandas as pd
import pytest

from financial_assistant.evaluation.challenge import (
    VERSION,
    questions,
    reference,
    score,
    freeze,
    digest,
)
from financial_assistant.execution.runner import encode_value


def item(family, index=0):
    return [q for q in questions() if q["query_type"] == family][index]


def test_fixed_design_no_duplicates_or_unfilled_slots():
    qs = questions()
    assert len(qs) == 120 and len({q["question"] for q in qs}) == 120
    assert Counter(q["track"] for q in qs) == {"supported": 60, "frontier": 36, "abstention": 24}
    assert all("{" not in q["question"] for q in qs)
    assert all(n == 6 for n in Counter(q["template_family_id"] for q in qs).values())
    old = Path(__file__).resolve().parents[2] / "evaluation/questions/nlp_bench_v2"
    prior = {
        json.loads(line)["question"]
        for p in old.glob("*.jsonl")
        for line in p.read_text(encoding="utf-8").splitlines()
    }
    assert not prior.intersection(q["question"] for q in qs)


def test_gold_lookup_and_annual_trend(synthetic):
    q = item("multi_metric")
    expected = (
        synthetic["df"]
        .loc[
            lambda d: d.ticker.eq("HPG") & d.period.eq("2024Q1"),
            ["ticker", "period", "revenue", "net_income", "cfo"],
        ]
        .reset_index(drop=True)
    )
    pd.testing.assert_frame_equal(reference(q, synthetic), expected)
    q = item("annual_multi_trend")
    actual = reference(q, synthetic)
    assert actual.year.tolist() == [2023, 2024] and list(actual.columns) == [
        "ticker",
        "year",
        "revenue",
        "net_income",
    ]


def test_reference_inclusive_sign_and_boolean_grouping(synthetic):
    frames = {k: v.copy() for k, v in synthetic.items()}
    d = frames["df"]
    # Four distinct boundary/logic witnesses, all in the tested quarter.
    idx = d.loc[d.period.eq("2024Q1")].index[:4]
    d.loc[idx, ["revenue", "net_income", "cfo"]] = [
        [1000, 0, 1],
        [1001, -1, 1],
        [999, -1, -1],
        [1001, 1, -1],
    ]
    inc = reference(item("inclusive_unit"), frames)
    assert set(inc.ticker) == set(d.loc[idx[:2], "ticker"]) | set(
        d.loc[
            d.period.eq("2024Q1") & ~d.index.isin(idx) & d.revenue.ge(1000) & d.net_income.le(0),
            "ticker",
        ]
    )
    nested = reference(item("nested_logic"), frames)
    assert d.loc[idx[1], "ticker"] in set(nested.ticker)
    assert d.loc[idx[3], "ticker"] in set(nested.ticker)
    assert d.loc[idx[0], "ticker"] not in set(nested.ticker)
    assert d.loc[idx[2], "ticker"] not in set(nested.ticker)


def test_reference_growth_uses_previous_quarter_across_year_boundary(synthetic):
    q = item("previous_quarter")  # HPG 2024Q1 versus 2023Q4, not 2023Q1.
    h = synthetic["df"].loc[lambda d: d.ticker.eq("HPG")].set_index("period").revenue
    assert reference(q, synthetic) == pytest.approx((h["2024Q1"] / h["2023Q4"] - 1) * 100)


def test_reference_weighted_margin_is_not_unweighted_mean(synthetic):
    q = item("weighted_margin")
    d = synthetic["df"].loc[lambda d: d.period.eq("2024Q1") & d.subindustry.eq("Thép")]
    actual = reference(q, synthetic)
    assert actual == pytest.approx(d.net_income.sum() / d.revenue.sum() * 100)
    assert actual != pytest.approx(d.net_margin.mean())


def test_reference_ttm_includes_exact_four_quarters(synthetic):
    q = item("ttm_sum")
    d = synthetic["df"].loc[
        lambda d: d.ticker.eq("HPG") & d.period.isin(["2023Q2", "2023Q3", "2023Q4", "2024Q1"])
    ]
    assert reference(q, synthetic) == pytest.approx(d.revenue.sum())
    missing = {k: v.copy() for k, v in synthetic.items()}
    missing["df"] = missing["df"].drop(d.index[0])
    assert pd.isna(reference(q, missing))


def test_reference_period_join_and_rank(synthetic):
    q = item("cross_period_filter")
    result = reference(q, synthetic)
    for r in result.itertuples():
        assert r.cfo < 0 and r.prior_net_income > 0
        previous = (
            synthetic["dfy"]
            .loc[lambda d: d.ticker.eq(r.ticker) & d.year.eq(2023), "net_income"]
            .iloc[0]
        )
        assert r.prior_net_income == previous
    q = item("growth_ranking")
    result = reference(q, synthetic)
    assert len(result) == 3 and q["params"]["exclude"] not in set(result.ticker)
    assert result.growth_pct.is_monotonic_decreasing


@pytest.mark.parametrize(
    "family", sorted({q["query_type"] for q in questions() if q["expected_action"] == "execute"})
)
def test_strict_judge_accepts_gold_itself(synthetic, family):
    q = item(family)
    value = reference(q, synthetic)
    assert score(q, {"result": encode_value(value)}, "execute", value) == (True, "ok")


def test_strict_judge_rejects_fallback_numeric_column_and_swaps(synthetic):
    q = item("multi_metric")
    v = reference(q, synthetic)
    truth = {"result": encode_value(v)}
    assert not score(q, truth, "execute", v.rename(columns={"revenue": "some_number"}))[0]
    swap = v.copy()
    swap[["revenue", "net_income"]] = swap[["net_income", "revenue"]].to_numpy()
    assert not score(q, truth, "execute", swap)[0]
    assert not score(q, truth, "clarify", v)[0]


def test_strict_judge_rejects_duplicates_wrong_scope_order(synthetic):
    q = item("growth_ranking")
    v = reference(q, synthetic)
    truth = {"result": encode_value(v)}
    assert not score(q, truth, "execute", v.iloc[::-1])[0]
    assert not score(q, truth, "execute", pd.concat([v.iloc[[0]]] * 3))[0]
    wrong = v.copy()
    wrong.loc[0, "ticker"] = "ZZZ"
    assert not score(q, truth, "execute", wrong)[0]
    duplicated = pd.concat([v, v[["growth_pct"]]], axis=1)
    assert not score(q, truth, "execute", duplicated)[0]


def test_strict_judge_empty_filter_and_extra_columns(synthetic):
    q = item("nested_logic")
    empty = reference(q, synthetic).iloc[:0]
    truth = {"result": encode_value(empty)}
    assert score(q, truth, "execute", empty.assign(unused=0))[0]
    assert not score(q, truth, "execute", pd.DataFrame())[0]


def test_freeze_idempotent_refuses_mutation_and_snapshot_change(synthetic, tmp_path):
    path = tmp_path / VERSION
    qs, truths, m = freeze(path, synthetic, snapshot={"fixture": "synthetic-v1"})
    assert m["files"]["challenge.jsonl"] == digest((path / "challenge.jsonl").read_bytes())
    freeze(path, synthetic, snapshot={"fixture": "synthetic-v1"})
    with pytest.raises(ValueError, match="Frozen suite differs"):
        freeze(path, synthetic, snapshot={"fixture": "synthetic-v2"})
    (path / "ground_truth.jsonl").write_bytes(b"edited gold")
    with pytest.raises(ValueError, match="Frozen suite differs"):
        freeze(path, synthetic, snapshot={"fixture": "synthetic-v1"})


def test_freeze_labels_missing_reference_before_prediction(synthetic, tmp_path):
    frames = {k: v.copy() for k, v in synthetic.items()}
    frames["df"] = frames["df"].loc[lambda d: ~(d.ticker.eq("HPG") & d.period.eq("2023Q4"))]
    qs, truths, m = freeze(tmp_path / VERSION, frames, snapshot={"fixture": "missing-quarter"})
    q = next(q for q in qs if q["question_id"] == "hard1_previous_quarter_01")
    assert q["expected_action"] == "no_data" and truths[q["question_id"]]["result"] is None
    assert q["track"] == "supported" and "before evaluation" in q["note"]


def test_tracked_suite_and_gold_match_frozen_hashes():
    path = Path(__file__).resolve().parents[2] / f"evaluation/questions/{VERSION}"
    m = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    for name, checksum in m["files"].items():
        assert digest((path / name).read_bytes()) == checksum
    assert m["questions"] == 120


def test_http_evaluation_serves_tracked_hard_summary(monkeypatch):
    import importlib.util
    from types import SimpleNamespace
    from fastapi.testclient import TestClient

    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("hard_benchmark_web_test", root / "app/server.py")
    web = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(web)
    fake = SimpleNamespace(
        config={"benchmark_version": "unused"}, risk=SimpleNamespace(config=None)
    )
    monkeypatch.setattr(web, "fa", lambda: fake)
    result = TestClient(web.app).get("/api/evaluation")
    assert result.status_code == 200
    hard = result.json()["hard_benchmark"]
    expected = json.loads(
        (root / f"reports/benchmarks/{VERSION}/summary.json").read_text(encoding="utf-8")
    )
    assert hard == expected and hard["questions"] == 120
    assert hard["methods"]["rule_based"]["completed"]


def test_llm_provider_unavailability_is_not_scored_as_model_accuracy():
    import importlib.util
    from types import SimpleNamespace
    from financial_assistant.nlp.llm import LLMReply

    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location(
        "hard_benchmark_cli_test", root / "scripts/evaluate_hard_benchmark.py"
    )
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    client = SimpleNamespace(
        model="fake", complete_json=lambda s, m: LLMReply(False, error="quota")
    )
    with pytest.raises(RuntimeError, match="No complete summary published"):
        cli.AvailableModel(client).complete_json("system", [])
    client.complete_json = lambda s, m: LLMReply(
        True, data={"action": "execute", "code": "import os"}
    )
    # An unusable generated program is a model answer for the sandbox to judge, not API downtime.
    assert cli.AvailableModel(client).complete_json("system", []).ok
