"""Freeze and evaluate nlp_hard_v1 without modifying the original benchmark or parser.

Default: rule_based only, no network. To evaluate LLM modes explicitly use --allow-network.
Use --data-root to read an existing local feature snapshot without copying raw data.
"""

import argparse
from datetime import datetime, timezone
import json
import re
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
import yaml

from financial_assistant.data.features import load_analytics
from financial_assistant.evaluation.challenge import VERSION, TRACKS, freeze, score, digest
from financial_assistant.evaluation.nlp import score_answer, summarize
from financial_assistant.execution.runner import SandboxRunner, decode_value
from financial_assistant.nlp.experiment import load_benchmark
from financial_assistant.nlp.generator import METHODS, TextToPandas
from financial_assistant.nlp.llm import load_local_env, make_llm
from financial_assistant.nlp.schema_linking.catalog import Catalog
from financial_assistant.assistant.service import FinancialAssistant


class AvailableModel:
    """Abort provider failures; generated-code execution failures still count as wrong answers."""

    def __init__(self, client):
        self.client, self.model = client, client.model

    def _call(self, complete, system, messages):
        reply = complete(system, messages)
        if not reply.ok:
            raise RuntimeError(f"Gemini unavailable: {reply.error}. No complete summary published.")
        return reply

    def complete_json(self, system, messages):
        return self._call(self.client.complete_json, system, messages)

    def complete_json_live(self, system, messages):
        return self._call(
            getattr(self.client, "complete_json_live", self.client.complete_json), system, messages
        )


def source_fingerprint():
    files = sorted((ROOT / "src/financial_assistant").rglob("*.py"))
    return digest(
        b"".join(p.relative_to(ROOT).as_posix().encode() + b"\0" + p.read_bytes() for p in files)
    )


def summarize_block(rows):
    n = len(rows)
    ex = [r for r in rows if r["expected_action"] == "execute"]
    return {
        "questions": n,
        "correct": sum(r["correct"] for r in rows),
        "overall_accuracy": sum(r["correct"] for r in rows) / n if n else None,
        "action_accuracy": sum(r["action_correct"] for r in rows) / n if n else None,
        "execute_questions": len(ex),
        "execution_accuracy": sum(r["correct"] for r in ex) / len(ex) if ex else None,
        "runtime_errors": sum(r["predicted_action"] == "error" for r in rows),
    }


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-root", type=Path, default=ROOT)
    ap.add_argument("--methods", nargs="+", choices=[*METHODS, "gemini"], default=["rule_based"])
    ap.add_argument(
        "--allow-network", action="store_true", help="Explicitly permit quota-consuming model calls"
    )
    ap.add_argument("--freeze-only", action="store_true")
    ap.add_argument(
        "--period-diagnostic",
        action="store_true",
        help="Post-hoc all-item period-format control; never a held-out score",
    )
    args = ap.parse_args()
    args.methods = list(dict.fromkeys(args.methods))
    if any(m != "rule_based" for m in args.methods) and not args.allow_network:
        ap.error(
            "LLM methods need --allow-network; no offline hybrid is reported as a model result."
        )
    data_root = args.data_root.resolve()
    app = yaml.safe_load((ROOT / "configs/app.yaml").read_text(encoding="utf-8"))
    ev = yaml.safe_load((ROOT / "configs/evaluation.yaml").read_text(encoding="utf-8"))
    feature = app["feature_version"]
    data = load_analytics(data_root, feature)
    frames = {
        "df": data["df"].drop(columns=["available_at", "period_end"], errors="ignore"),
        "dfy": data["dfy"],
    }
    folder = data_root / f"data/features/{feature}"
    snapshot = {
        "feature_version": feature,
        "files": {
            name: digest((folder / name).read_bytes())
            for name in ("analytics.parquet", "annual.parquet", "companies.parquet")
        },
    }
    qs, truths, manifest = freeze(
        ROOT / f"evaluation/questions/{VERSION}", frames, snapshot=snapshot
    )
    diagnostic_qs = [
        {
            **q,
            "question": re.sub(
                r"(?<![0-9])((?:19|20)[0-9]{2})Q([1-4])", r"quý \2/\1", q["question"]
            ),
        }
        for q in qs
    ]
    if args.period_diagnostic:
        diagnostic_path = ROOT / f"evaluation/questions/{VERSION}/period_format_diagnostic.jsonl"
        content = "".join(
            json.dumps(q, ensure_ascii=False, sort_keys=True) + "\n" for q in diagnostic_qs
        ).encode("utf-8")
        if diagnostic_path.exists() and diagnostic_path.read_bytes() != content:
            raise ValueError("Diagnostic differs; do not overwrite measured questions")
        diagnostic_path.write_bytes(content)
    print(
        f"Frozen {len(qs)} questions BEFORE model calls. sha256={manifest['files']['challenge.jsonl']}"
    )
    if args.freeze_only:
        return
    dictionary = json.loads((folder / "data_dictionary.json").read_text(encoding="utf-8")).get(
        "columns", {}
    )
    baseline, base_truth = load_benchmark(ROOT, ev["benchmark_version"])
    llm = None
    if args.allow_network:
        load_local_env(ROOT)
        llm = make_llm(app["nlp"], cache_dir=ROOT / app["nlp"]["llm_cache_dir"])
        if llm is None:
            raise SystemExit(
                "No Gemini key in current environment/repo .env. No model results produced."
            )
        llm = AvailableModel(llm)
    catalog = Catalog.from_frames(data["df"], data["companies"])
    source_sha = source_fingerprint()
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip()
    report = ROOT / f"reports/benchmarks/{VERSION}"
    report.mkdir(parents=True, exist_ok=True)
    all_rows = []
    methods = {}
    with SandboxRunner(frames, timeout=app["nlp"]["sandbox_timeout_seconds"]) as runner:
        engine = TextToPandas(
            frames,
            catalog,
            runner,
            dictionary=dictionary,
            examples=baseline["examples"],
            llm=llm,
            max_repairs=app["nlp"]["max_repairs"],
        )
        service = FinancialAssistant.__new__(FinancialAssistant)
        service.config, service.nlp, service.catalog = app, engine, catalog
        service.df, service.dfy, service.companies = data["df"], data["dfy"], data["companies"]
        service.llm_available = llm is not None

        def answer(text, method):
            if method != "gemini":
                return engine.answer(text, method)
            payload = service.ask(text, "gemini")
            return SimpleNamespace(
                action=payload["action"],
                value=decode_value(payload["result"]) if payload.get("result") else None,
                error=payload.get("error"),
                code=payload.get("code", ""),
                source=payload.get("source", ""),
                latency_ms=payload.get("latency_ms", 0),
                attempts=payload.get("attempts", 0),
                llm_input_tokens=0,
                llm_output_tokens=payload.get("llm_tokens", 0),
                llm_latency_ms=0,
            )

        for method in args.methods:
            rows = []
            for q in qs:
                a = answer(q["question"], method)
                correct, reason = score(
                    q,
                    truths[q["question_id"]],
                    a.action,
                    a.value,
                    rtol=ev["numeric"]["rtol"],
                    atol=ev["numeric"]["atol"],
                )
                row = {
                    "question_id": q["question_id"],
                    "family": q["template_family_id"],
                    "track": q["track"],
                    "method": method,
                    "question": q["question"],
                    "expected_action": q["expected_action"],
                    "predicted_action": a.action,
                    "action_correct": a.action == q["expected_action"],
                    "correct": bool(correct),
                    "reason": reason,
                    "error": a.error,
                    "code": a.code,
                    "latency_ms": a.latency_ms,
                    "source": a.source,
                    "llm_tokens": a.llm_input_tokens + a.llm_output_tokens,
                }
                rows.append(row)
            # Original test measured on the SAME code/data, retained with its original scoring contract.
            base_rows = []
            for q in baseline["test"]:
                a = answer(q["question"], method)
                base_rows.append(score_answer(q, base_truth[q["question_id"]], a, ev))
            summary = summarize_block(rows)
            if args.period_diagnostic:
                diagnostic_rows = []
                for q in diagnostic_qs:
                    a = answer(q["question"], method)
                    correct, reason = score(q, truths[q["question_id"]], a.action, a.value)
                    diagnostic_rows.append(
                        {
                            "question_id": q["question_id"],
                            "question": q["question"],
                            "family": q["template_family_id"],
                            "track": q["track"],
                            "method": method,
                            "expected_action": q["expected_action"],
                            "predicted_action": a.action,
                            "action_correct": a.action == q["expected_action"],
                            "correct": bool(correct),
                            "reason": reason,
                            "code": a.code,
                            "error": a.error,
                        }
                    )
                diag = summarize_block(diagnostic_rows)
                diag["by_track"] = {
                    t: summarize_block([r for r in diagnostic_rows if r["track"] == t])
                    for t in TRACKS
                }
                diag["by_family"] = {
                    f: summarize_block([r for r in diagnostic_rows if r["family"] == f])
                    for f in sorted({r["family"] for r in rows})
                }
                diag["post_hoc"] = True
                diag["changed_questions"] = sum(
                    a["question"] != b["question"] for a, b in zip(qs, diagnostic_qs)
                )
                diag["questions_sha256"] = digest(content)
                summary["period_format_diagnostic"] = diag
                pd.DataFrame(diagnostic_rows).to_csv(
                    report / f"{method}_period_diagnostic.csv", index=False, encoding="utf-8-sig"
                )
            summary["completed"] = True
            summary["by_track"] = {
                t: summarize_block([r for r in rows if r["track"] == t]) for t in TRACKS
            }
            summary["by_family"] = {
                f: summarize_block([r for r in rows if r["family"] == f])
                for f in sorted({r["family"] for r in rows})
            }
            summary["original_test"] = summarize(pd.DataFrame(base_rows))
            summary["llm_enabled"] = llm is not None
            summary["model"] = getattr(llm, "model", None) if method != "rule_based" else None
            methods[method] = summary
            all_rows.extend(rows)
            pd.DataFrame(rows).to_csv(report / f"{method}.csv", index=False, encoding="utf-8-sig")
            print(
                method, json.dumps({t: summary["by_track"][t] for t in TRACKS}, ensure_ascii=False)
            )
    artifact = {
        "version": VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "questions": len(qs),
        "questions_sha256": manifest["files"]["challenge.jsonl"],
        "ground_truth_sha256": manifest["files"]["ground_truth.jsonl"],
        "feature_version": feature,
        "snapshot": snapshot,
        "git_head": head,
        "source_sha256": source_sha,
        "runner_sha256": digest(Path(__file__).read_bytes()),
        "protocol": "first locally authored challenge measurement; no parser changes or question selection after scoring",
        "scoring": "strict named-column scoring for hard suite; original contract for original-test comparison",
        "not_measured": [m for m in ("hybrid", "llm_full", "gemini") if m not in methods],
        "methods": methods,
    }
    # Each method has its own CSV; summary only describes this exact complete invocation.
    (report / "summary.json").write_bytes(
        (json.dumps(artifact, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    )
    lines = [
        "# Kết quả benchmark khó " + VERSION,
        "",
        "Bộ câu hỏi được đóng băng trước khi chạy; không sửa parser hoặc lọc câu theo kết quả.",
        "Đây là bộ thử thách tự biên soạn, chưa được người gán nhãn độc lập duyệt; không đại diện thống kê cho mọi người dùng.",
        "Điểm thấp ở nhóm mở rộng là khoảng trống tính năng, không tự động là lỗi trong phạm vi đã cam kết.",
        "",
        "| Phương pháp | Test cũ | Đã hỗ trợ (60) | Mở rộng (36) | Hỏi lại/thiếu dữ liệu (24) | Toàn bộ (120) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for m, s in methods.items():
        numbers = [
            s["original_test"]["overall_accuracy"],
            *[s["by_track"][t]["overall_accuracy"] for t in TRACKS],
            s["overall_accuracy"],
        ]
        lines.append("| " + m + " | " + " | ".join(f"{x:.1%}" for x in numbers) + " |")
    if args.period_diagnostic:
        lines += [
            "",
            "## Đối chứng định dạng kỳ (hậu kiểm, không phải held-out mới)",
            "",
            "Sau khi quan sát lỗi parser đọc `2024Q1` thành năm 1, đổi toàn bộ kỳ dạng YYYYQn sang `quý n/YYYY` cho TẤT CẢ câu, giữ nguyên gold; không chọn riêng câu sai. Không sửa bộ câu hỏi gốc hoặc parser.",
            "",
            "| Phương pháp | Nguyên bản | Đổi định dạng kỳ | Đã hỗ trợ | Mở rộng | Hỏi lại/thiếu dữ liệu |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for m, s in methods.items():
            d = s["period_format_diagnostic"]
            values = [
                s["overall_accuracy"],
                d["overall_accuracy"],
                *[d["by_track"][t]["overall_accuracy"] for t in TRACKS],
            ]
            lines.append("| " + m + " | " + " | ".join(f"{v:.1%}" for v in values) + " |")
        lines += [
            "",
            "Điểm nguyên bản bị chi phối bởi một lỗi định dạng kỳ dùng lặp lại; không diễn giải 120 câu như 120 quan sát độc lập. Hai điều kiện chấm cùng scorer.",
        ]
    lines += [
        "",
        "Không gộp điểm test cũ và bộ khó thành một tỷ lệ chung. Test cũ dùng scorer gốc; bộ khó yêu cầu đúng tên cột số liệu, đủ hàng, khóa duy nhất và thứ tự xếp hạng.",
        "Các phương pháp không có trong bảng CHƯA được đo; không suy diễn điểm luật thành điểm Gemini/hybrid.",
        "",
        "## Chi tiết theo họ câu",
        "",
        "| Họ câu | Nhóm | " + " | ".join(methods) + " |",
        "|---|---|" + "---:|" * len(methods),
    ]
    for f in sorted({q["template_family_id"] for q in qs}):
        t = next(q["track"] for q in qs if q["template_family_id"] == f)
        lines.append(
            "| "
            + f
            + " | "
            + t
            + " | "
            + " | ".join(f"{s['by_family'][f]['correct']}/6" for s in methods.values())
            + " |"
        )
    lines += [
        "",
        "Sai từng câu và mã dự đoán nằm trong CSV đi kèm. SHA-256 câu hỏi: `"
        + artifact["questions_sha256"]
        + "`.",
    ]
    (report / "RESULTS.md").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    print("Reports:", report)


if __name__ == "__main__":
    main()
