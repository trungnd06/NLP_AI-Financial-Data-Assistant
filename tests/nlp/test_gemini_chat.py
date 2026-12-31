"""Web Gemini mode calls the model on every turn without weakening financial execution."""

import json
from types import SimpleNamespace

import pytest

from financial_assistant.assistant.conversation import ConversationalAssistant
from financial_assistant.assistant.service import FinancialAssistant
from financial_assistant.execution import run_inline
from financial_assistant.nlp.generator import TextToPandas
from financial_assistant.nlp.llm import GeminiClient, LLMReply
from financial_assistant.nlp.schema_linking.catalog import Catalog


class Model:
    def __init__(self):
        self.calls = []
        self.data = {"action": "explain", "message": "Câu trả lời từ Gemini.", "code": ""}
        self.ok = True

    def complete_json(self, system, messages):
        self.calls.append((system, [dict(m) for m in messages]))
        return LLMReply(
            self.ok,
            data=self.data,
            error=None if self.ok else "Lỗi Gemini API 429.",
            input_tokens=12,
            output_tokens=8,
        )

    def complete_json_live(self, system, messages):
        return self.complete_json(system, messages)


@pytest.fixture
def service(synthetic):
    a = FinancialAssistant.__new__(FinancialAssistant)
    a.config = {"nlp": {"default_method": "gemini"}, "feature_version": "synthetic"}
    a.df, a.dfy = synthetic["df"], synthetic["dfy"]
    a.catalog = Catalog.from_frames(a.df, synthetic["companies"])
    frames = {"df": a.df, "dfy": a.dfy}
    a.executions = []

    def run(code):
        a.executions.append(code)
        return run_inline(code, frames)

    a.model = Model()
    a.llm_available = True
    a.nlp = TextToPandas(frames, a.catalog, SimpleNamespace(run=run), llm=a.model, max_repairs=1)
    a.risk = SimpleNamespace(ready=False)
    return a


@pytest.mark.parametrize(
    "question",
    [
        "xin chào",
        "cảm ơn",
        "Python là gì?",
        "Hướng dẫn học tiếng Anh",
        "ROA là gì?",
        "Giá cổ phiếu HPG hôm nay",
        "bắt đầu lại",
    ],
)
def test_every_question_reaches_gemini(service, question):
    result = ConversationalAssistant(service).ask(question)
    assert len(service.model.calls) == 1
    assert json.loads(service.model.calls[0][1][-1]["content"])["question"] == question
    assert result["action"] == "explain" and result["method"] == "gemini"
    assert result["source"] == "llm" and result["llm_tokens"] == 20
    assert not result["code"] and not service.executions
    assert "Gemini" in result["provenance"]["data"]
    assert "action='out_of_scope' với" not in service.model.calls[0][0]


def test_financial_numbers_and_followups_stay_exact(service):
    chat = ConversationalAssistant(service)
    first = chat.ask("Doanh thu HPG năm 2024")
    second = chat.ask("Còn lợi nhuận?", conversation_id=first["conversation"]["id"])
    assert len(service.model.calls) == 2 and len(service.executions) == 2
    assert second["frame"]["metrics"] == ["net_income"]
    assert second["frame"]["period"]["year"] == 2024
    assert second["frame"]["tickers"] == ["HPG"]
    table = second["result"]
    expected = service.dfy.loc[lambda d: d.ticker.eq("HPG") & d.year.eq(2024), "net_income"].iloc[0]
    assert table["rows"][0][table["columns"].index("net_income")] == pytest.approx(expected)
    assert second["gemini_routed"] and second["source"] == "rule"


def test_risk_also_calls_gemini_before_using_saved_model(service):
    result = ConversationalAssistant(service).ask("Rủi ro tài chính của HPG thế nào?")
    assert len(service.model.calls) == 1
    assert result["action"] == "not_configured" and result["gemini_routed"]


def test_financial_filters_and_exclusion_are_not_replaced_by_model_code(service):
    service.model.data = {"action": "execute", "code": "result = 999"}
    result = service.ask("Doanh nghiệp doanh thu >= 1000 tỷ và LNST <= 0 năm 2024, loại trừ HPG")
    assert len(service.model.calls) == 1 and result["action"] == "execute"
    assert ">=" in result["code"] and "<=" in result["code"]
    assert result["frame"]["excluded_tickers"] == ["HPG"]
    table = result["result"]
    assert "HPG" not in [r[table["columns"].index("ticker")] for r in table["rows"]]
    assert all(r[table["columns"].index("net_income")] <= 0 for r in table["rows"])


def test_scope_guard_still_calls_model_and_prevents_global_execution(service):
    service.model.data = {"action": "execute", "code": "result = df.head(3)"}
    result = ConversationalAssistant(service).ask("ROE của công ty thứ hai là bao nhiêu?")
    assert len(service.model.calls) == 1
    assert result["action"] == "clarify" and not result["code"]
    assert not service.executions


def test_previous_result_scope_stays_local(service):
    chat = ConversationalAssistant(service)
    first = chat.ask("Top 3 doanh nghiệp doanh thu cao nhất năm 2024")
    second = chat.ask(
        "Trong số đó, công ty nào có lợi nhuận âm?", conversation_id=first["conversation"]["id"]
    )
    assert len(service.model.calls) == 2
    assert second["action"] == "execute" and second["conversation"]["result_scope"]["count"] == 3
    assert len(second["frame"]["tickers"]) == 3


def test_general_chat_never_runs_code_from_explanation(service):
    service.model.data = {
        "action": "explain",
        "message": "Python là ngôn ngữ lập trình.",
        "code": "import os",
    }
    result = service.ask("Python là gì?")
    assert result["action"] == "explain" and result["type"] == "chat"
    assert not result["code"] and result["result"] is None and not service.executions


def test_unknown_financial_query_runs_only_in_existing_sandbox(service):
    service.model.data = {"action": "execute", "code": "import os\nresult = 1"}
    result = service.ask("Phân tích theo công thức tùy chỉnh")
    assert result["action"] == "error" and result["result"] is None
    assert len(service.model.calls) == 2 and result["llm_tokens"] == 40
    assert all("import os" in code for code in service.executions)


@pytest.mark.parametrize(
    "data",
    [[], {}, {"action": "explain", "message": []}, {"action": "explain", "assumptions": [123]}],
)
def test_bad_model_payload_returns_explicit_error(service, data):
    service.model.data = data
    result = service.ask("Python là gì?")
    assert result["action"] == "error" and not service.executions


def test_api_failure_does_not_silently_fall_back_to_rules(service):
    service.model.ok = False
    result = service.ask("Doanh thu HPG năm 2024")
    assert result["action"] == "error" and "429" in result["error"]
    assert not service.executions


def test_missing_key_is_explicit(service):
    service.nlp.llm, service.llm_available = None, False
    result = service.ask("xin chào")
    assert result["action"] == "error" and "GEMINI_API_KEY" in result["error"]
    assert result["method"] == "gemini" and not service.executions


def test_chat_history_bounded_isolated_and_resettable(service):
    chat = ConversationalAssistant(service)
    first = chat.ask("Tôi tên là An")
    identifier = first["conversation"]["id"]
    followup = chat.ask("Còn ví dụ nữa?", conversation_id=identifier)
    assert followup["action"] == "explain"
    assert "Tôi tên là An" in service.model.calls[-1][1][0]["content"]
    chat.ask("Bạn nhớ tên tôi không?")
    assert len(service.model.calls[-1][1]) == 1  # Separate browser tab/session.
    for _ in range(5):
        chat.ask("Python là gì?", conversation_id=identifier)
    with chat.store.open(identifier) as (_, session, _):
        assert len(session.dialogue) == 6
        assert sum(len(m["content"]) for m in session.dialogue) <= 6000
    reset = chat.ask("bắt đầu lại", conversation_id=identifier)
    assert reset["conversation"]["cleared"] and len(service.model.calls[-1][1]) == 1
    chat.store.delete(identifier)
    result = chat.ask("Python là gì?", conversation_id=identifier)
    assert result["conversation"]["reset"] and len(service.model.calls[-1][1]) == 1


def test_general_chat_preserves_financial_context(service):
    chat = ConversationalAssistant(service)
    first = chat.ask("Doanh thu HPG năm 2024")
    identifier = first["conversation"]["id"]
    chat.ask("Python là gì?", conversation_id=identifier)
    result = chat.ask("Còn lợi nhuận?", conversation_id=identifier)
    assert result["action"] == "execute"
    assert result["frame"]["tickers"] == ["HPG"] and result["frame"]["period"]["year"] == 2024


def test_live_chat_does_not_replay_disk_cache(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-for-offline-test")
    calls = []
    data = {"action": "explain", "message": "Xin chào", "code": ""}

    def transport(body, key):
        calls.append(body)
        return {"candidates": [{"content": {"parts": [{"text": json.dumps(data)}]}}]}

    client = GeminiClient("test-model", cache_dir=tmp_path, min_interval=0, transport=transport)
    messages = [{"role": "user", "content": "xin chào"}]
    client.complete_json("system", messages)  # Populate the old benchmark cache.
    assert client.complete_json("system", messages).cached
    assert not client.complete_json_live("system", messages).cached
    assert not client.complete_json_live("system", messages).cached
    assert len(calls) == 3


@pytest.mark.parametrize("question", ["Còn quy trình thì sao?", "Còn ví dụ nữa?"])
def test_general_followups_are_not_forced_into_financial_clarifications(service, question):
    result = ConversationalAssistant(service).ask(question)
    assert result["action"] == "explain" and result["type"] == "chat"
    assert len(service.model.calls) == 1 and not service.executions


def test_missing_financial_metric_cannot_be_replaced_with_model_claim(service):
    service.model.data = {"action": "explain", "message": "EPS của HPG là 999.", "code": ""}
    result = service.ask("EPS của HPG năm 2024")
    assert len(service.model.calls) == 1 and result["action"] == "no_data"
    assert "999" not in (result.get("explanation") or "") and not service.executions


def test_web_default_routes_all_turns_and_advertises_gemini(service, monkeypatch):
    import importlib.util
    from pathlib import Path

    from fastapi.testclient import TestClient

    spec = importlib.util.spec_from_file_location(
        "gemini_chat_api_test", Path(__file__).resolve().parents[2] / "app/server.py"
    )
    web = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(web)
    service.llm_model, service.llm_provider = "test-model", "gemini"
    service.config["benchmark_version"] = "test-benchmark"
    service.risk.config = None
    monkeypatch.setattr(web, "fa", lambda: service)
    monkeypatch.setitem(web.STATE, "conversation", ConversationalAssistant(service))
    client = TestClient(web.app)  # Synthetic state; do not load real data or keys.
    meta = client.get("/api/meta").json()
    assert meta["default_method"] == "gemini"
    assert [method["id"] for method in meta["methods"]] == ["gemini"]
    first = client.post("/api/ask", json={"question": "xin chào"}).json()
    second = client.post(
        "/api/ask",
        json={"question": "Python là gì?", "conversation_id": first["conversation"]["id"]},
    ).json()
    assert first["action"] == second["action"] == "explain" and len(service.model.calls) == 2
    assert second["conversation"]["turn"] == 2
