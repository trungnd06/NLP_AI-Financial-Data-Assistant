"""Risk radar gets the complete catalog, never truncated query-table envelopes."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("radar_api_test", ROOT / "app/server.py")
web = importlib.util.module_from_spec(spec)
spec.loader.exec_module(web)


def fixture():
    n = 2501
    companies = pd.DataFrame(
        {
            "ticker": [f"DN{i:04}" for i in range(n + 2)],
            "short_name": [f"Company {i}" for i in range(n + 2)],
            "industry": ["Industry"] * (n + 2),
        }
    )
    rank = companies.iloc[:n].copy()
    rank["score"] = np.linspace(0, 1, n)
    rank["alert"] = rank.score >= 0.8
    rank["window_end_period"] = "2025Q4"
    rank["target_period"] = "2026Q1"
    rank["decision_at"] = pd.Timestamp("2026-02-14")
    rank["threshold"] = 0.8
    rank["split"] = "inference"
    distressed = rank.iloc[:1].copy()
    distressed["ticker"] = f"DN{n:04}"
    distressed["split"] = "distressed"
    distressed["score"] = np.nan

    def ranking(industry=None, split="inference", top=None):
        result = rank.sort_values("score", ascending=False)
        return result.head(top) if top else result

    return SimpleNamespace(
        companies=companies,
        risk_ranking=ranking,
        risk_presentation=lambda: {},
        risk=SimpleNamespace(
            ready=True,
            scores=pd.concat([rank, distressed], ignore_index=True),
            selected={},
            registry={},
            config={"risk_version": "fixture"},
        ),
    )


def test_api_radar_is_not_limited_by_top_or_query_serialization(monkeypatch):
    fake = fixture()
    monkeypatch.setattr(web, "fa", lambda: fake)
    response = TestClient(web.app).get("/api/risk?top=3")
    assert response.status_code == 200
    data = response.json()
    assert len(data["table"]["rows"]) == 3
    assert len(data["radar_companies"]) == 2503
    assert sum(c["status"] == "scored" for c in data["radar_companies"]) == 2501
    assert sum(c["status"] == "distressed" for c in data["radar_companies"]) == 1
    assert sum(c["status"] == "unscored" for c in data["radar_companies"]) == 1
    assert next(c for c in data["radar_companies"] if c["ticker"] == "DN0000")["score"] == 0
    assert next(c for c in data["radar_companies"] if c["status"] == "unscored")["score"] is None


def test_empty_ranking_does_not_fabricate_risk_scores():
    fake = fixture()
    fake.risk_ranking = lambda *a, **kw: pd.DataFrame()
    data = web._risk_radar_companies(fake)
    assert len(data) == 2503
    assert all(c["score"] is None for c in data)
    assert sum(c["status"] == "distressed" for c in data) == 1


def test_industry_filter_covers_unscored_companies_too():
    fake = fixture()
    fake.companies.loc[0, "industry"] = "Other"
    fake.risk_ranking = lambda *a, **kw: pd.DataFrame()
    data = web._risk_radar_companies(fake, "Other")
    assert len(data) == 1 and data[0]["ticker"] == "DN0000"


def test_radar_preserves_scores_at_exact_display_boundary():
    fake = fixture()
    threshold = 0.8365202025249249
    original = fake.risk_ranking

    def ranking(*args, **kwargs):
        rows = original(*args, **kwargs).copy()
        rows.loc[rows.ticker.eq("DN0001"), "score"] = threshold
        return rows

    fake.risk_ranking = ranking
    data = web._risk_radar_companies(fake)
    assert next(c["score"] for c in data if c["ticker"] == "DN0001") == threshold
