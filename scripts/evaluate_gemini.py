"""Gemini llm_full on the SAME frozen calibration inputs; saves each answer and resumes safely.

python scripts/evaluate_gemini.py --robustness --allow-network --data-root ... --env-root ...
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
import yaml

from financial_assistant.data.features import load_analytics
from financial_assistant.evaluation.benchmark import VERSION, freeze
from financial_assistant.evaluation.benchmark_scoring import read_jsonl, score
from financial_assistant.evaluation.challenge import digest
from financial_assistant.evaluation.hard_robustness import STYLES, build_variants
from financial_assistant.evaluation.llm_progress import (
    Ledger,
    MeasuredClient,
    ModelOutputError,
    ProviderUnavailable,
    atomic_json,
    summarize_progress,
)
from financial_assistant.execution.runner import SandboxRunner, encode_value
from financial_assistant.nlp.generator import Answer, TextToPandas
from financial_assistant.nlp.llm import load_local_env, make_llm
from financial_assistant.nlp.schema_linking.catalog import Catalog


class CacheMiss(RuntimeError):
    pass


class CachedOnlyClient:
    def __init__(self, client):
        self.client, self.model = client, client.model

    def complete_json(self, system, messages):
        path = self.client._cache_path(self.client._body(system, messages))
        if path is None or not path.is_file():
            raise CacheMiss("No exact response cache; skip before rate-limit waiting")
        return self.client.complete_json(system, messages)


def forbid_network(body, key):
    raise CacheMiss("No exact response cache; network is disabled in cache-only mode")


def plot_compare(output, rule, llm):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import font_manager
    import matplotlib.pyplot as plt
    import numpy as np

    font = Path("C:/Windows/Fonts/arial.ttf")
    if font.is_file():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(font)).get_name()
    names = [STYLES[r["perturbation"]] for r in llm["results"]]
    positions = np.arange(len(names))
    width = 0.34
    original = {r["perturbation"]: r for r in rule["results"]}
    rv = [original[r["perturbation"]]["accuracy"] * 100 for r in llm["results"]]
    lv = [r["accuracy"] * 100 for r in llm["results"]]
    fig, ax = plt.subplots(figsize=(11, 6.3))
    a = ax.barh(positions - width / 2, rv, height=width, color="#3898c9", label="Bộ luật")
    b = ax.barh(positions + width / 2, lv, height=width, color="#8c52ff", label="Gemini · llm_full")
    ax.set_yticks(positions, names)
    ax.invert_yaxis()
    ax.set_xlim(0, 110)
    ax.set_xlabel("Tỷ lệ đúng (%) · cùng câu hỏi, gold và cách chấm")
    ax.set_title(
        "So sánh bộ luật và Gemini — "
        + llm["version"]
        + "\n120 mục mỗi kiểu · bộ hiệu chỉnh đã biết",
        fontsize=13,
        pad=42,
    )
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=False)
    ax.grid(axis="x", alpha=0.15)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    for bar in list(a) + list(b):
        ax.text(
            bar.get_width() + 0.7,
            bar.get_y() + bar.get_height() / 2,
            f"{bar.get_width():.1f}%".replace(".", ","),
            va="center",
            fontsize=9,
        )
    fig.text(
        0.02,
        0.02,
        "Gemini tự sinh mã (llm_full), khác luồng web ưu tiên luật; development/calibration, không phải test độc lập.",
        fontsize=8,
        color="#555",
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    for ext in ("png", "pdf", "svg"):
        fig.savefig(output / f"comparison.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--robustness", action="store_true")
    ap.add_argument("--allow-network", action="store_true")
    ap.add_argument(
        "--cache-only",
        action="store_true",
        help="Only replay exact cached requests; never contact the provider.",
    )
    ap.add_argument("--data-root", type=Path, default=ROOT)
    ap.add_argument("--env-root", type=Path, default=ROOT)
    ap.add_argument("--run-id", default="gemini_llm_full")
    ap.add_argument(
        "--max-items",
        type=int,
        default=0,
        help="Pause after this many new items; 0 means all pending items.",
    )
    args = ap.parse_args()
    if not args.allow_network and not args.cache_only:
        ap.error("Use --allow-network for API calls or --cache-only for offline replay.")
    if not args.run_id or any(
        c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
        for c in args.run_id
    ):
        ap.error("--run-id must be a simple directory name")
    qs, truths, manifest = freeze(ROOT)
    variants = build_variants(qs)
    if not args.robustness:
        variants = [v for v in variants if v["perturbation"] == "original"]
    vpath = (
        ROOT
        / "evaluation/questions/benchmark"
        / ("robustness.jsonl" if args.robustness else "original.jsonl")
    )
    if not vpath.is_file():
        raise ValueError("Run rule benchmark first to freeze the corresponding input variants")
    stored = read_jsonl(vpath)
    if stored != variants:
        raise ValueError("Rule/Gemini inputs differ; stop before any model call")
    app = yaml.safe_load((ROOT / "configs/app.yaml").read_text(encoding="utf-8"))
    feature = manifest["snapshot"]["feature_version"]
    feature_dir = args.data_root.resolve() / f"data/features/{feature}"
    for name, sha in manifest["snapshot"]["files"].items():
        if digest((feature_dir / name).read_bytes()) != sha:
            raise ValueError("Data snapshot differs: " + name)
    load_local_env(ROOT)
    load_local_env(args.env_root.resolve())
    llm = make_llm(app["nlp"], cache_dir=ROOT / "data/llm_cache/benchmark")
    if llm is None:
        raise SystemExit("No Gemini key configured; no results produced")
    if args.cache_only:
        llm._transport = forbid_network  # A cache miss cannot cause an HTTP request.
        llm = CachedOnlyClient(llm)
    measured = MeasuredClient(llm)
    examples = read_jsonl(ROOT / f"evaluation/questions/{app['benchmark_version']}/examples.jsonl")
    if {q["source_question_id"] for q in qs}.intersection(q["question_id"] for q in examples):
        raise ValueError("Evaluation examples overlap with test question IDs")
    output = ROOT / "reports/benchmark" / args.run_id
    contract = {
        "version": VERSION,
        "method": "llm_full",
        "model": llm.model,
        "questions_sha256": manifest["files"]["questions.jsonl"],
        "gold_sha256": manifest["files"]["ground_truth.jsonl"],
        "variants_sha256": digest(vpath.read_bytes()),
        "examples_sha256": digest(
            (ROOT / f"evaluation/questions/{app['benchmark_version']}/examples.jsonl").read_bytes()
        ),
        "snapshot": manifest["snapshot"],
        "max_repairs": app["nlp"]["max_repairs"],
        "source_sha256": digest(
            b"".join(
                p.relative_to(ROOT).as_posix().encode() + p.read_bytes()
                for p in sorted((ROOT / "src/financial_assistant").rglob("*.py"))
            )
        ),
    }
    ledger = Ledger(output, contract, variants)
    started = time.perf_counter()
    qmap = {q["question_id"]: q for q in qs}

    def publish(status, error=None, current=None):
        s = summarize_progress(ledger.rows, variants, manifest["by_level"], status)
        for block in s["results"]:
            block["label"] = STYLES[block["perturbation"]]
        s.update(
            version=VERSION,
            method="llm_full",
            provider="gemini",
            model=llm.model,
            run_signature=ledger.signature,
            questions=len(qs),
            unique_question_texts=manifest["unique_question_texts"],
            by_level=manifest["by_level"],
            questions_sha256=contract["questions_sha256"],
            ground_truth_sha256=contract["gold_sha256"],
            variants_sha256=contract["variants_sha256"],
            snapshot=manifest["snapshot"],
            updated_at=datetime.now(timezone.utc).isoformat(),
            current_question=current,
            error=error,
            process_elapsed_seconds=round(time.perf_counter() - started, 2),
            model_versions=sorted({m for r in ledger.rows for m in r.get("model_versions", [])}),
            note="Gemini llm_full (self-generated Pandas), not the rule-prioritizing web mode. Calibration data already known, not held-out. Partial accuracy is not a completed benchmark score.",
        )
        atomic_json(output / "summary.json", s)
        return s

    publish("running")
    print(
        f"Start/resume Gemini {llm.model}: {len(ledger.rows)}/{len(variants)} completed. Inputs match rule run.",
        flush=True,
    )
    data = load_analytics(args.data_root.resolve(), feature)
    frames = {
        "df": data["df"].drop(columns=["available_at", "period_end"], errors="ignore"),
        "dfy": data["dfy"],
    }
    dictionary = json.loads((feature_dir / "data_dictionary.json").read_text(encoding="utf-8")).get(
        "columns", {}
    )
    count = 0
    cache_misses = 0
    try:
        with SandboxRunner(frames, timeout=app["nlp"]["sandbox_timeout_seconds"]) as runner:
            engine = TextToPandas(
                frames,
                Catalog.from_frames(data["df"], data["companies"]),
                runner,
                dictionary=dictionary,
                examples=examples,
                llm=measured,
                max_repairs=app["nlp"]["max_repairs"],
            )
            for v in variants:
                if (v["question_id"], v["perturbation"]) in ledger.done:
                    continue
                q = qmap[v["question_id"]]
                measured.begin()
                publish("running", current={k: v[k] for k in ("question_id", "perturbation")})
                try:
                    a = engine.answer(v["question"], "llm_full")
                except CacheMiss:
                    cache_misses += 1
                    continue
                except ModelOutputError as exc:
                    a = Answer(v["question"], "llm_full", "error", source="llm", error=str(exc))
                except ProviderUnavailable as exc:
                    publish(
                        "blocked",
                        error=str(exc),
                        current={k: v[k] for k in ("question_id", "perturbation")},
                    )
                    print(f"BLOCKED after {len(ledger.rows)}/{len(variants)}: {exc}", flush=True)
                    return 2
                correct, reason = score(q, truths[q["question_id"]], a.action, a.value)
                ledger.append(
                    {
                        **v,
                        "method": "llm_full",
                        "level": q["level"],
                        "family": q["template_family_id"],
                        "expected_action": q["expected_action"],
                        "predicted_action": a.action,
                        "correct": bool(correct),
                        "reason": reason,
                        "code": a.code,
                        "error": a.error,
                        "predicted_result": encode_value(a.value) if a.value is not None else None,
                        "source": a.source,
                        "attempts": a.attempts,
                        "latency_ms": a.latency_ms,
                        "llm_input_tokens": measured.input_tokens,
                        "llm_output_tokens": measured.output_tokens,
                        "llm_calls": measured.calls,
                        "cached_calls": measured.cached_calls,
                        "model_versions": sorted(measured.models),
                        "finished_at": datetime.now(timezone.utc).isoformat(),
                    }
                )
                count += 1
                publish("running")
                print(
                    f"{len(ledger.rows)}/{len(variants)} | {v['perturbation']} | {q['question_id']} | {'correct' if correct else reason} | tokens {measured.input_tokens + measured.output_tokens}",
                    flush=True,
                )
                if args.max_items and count >= args.max_items and len(ledger.rows) < len(variants):
                    publish("paused")
                    print("Paused at requested item limit; re-run to resume.", flush=True)
                    return 0
    except KeyboardInterrupt:
        publish("paused", error="Interrupted by user")
        return 130
    except Exception as exc:
        publish("error", error=f"{type(exc).__name__}: {exc}")
        raise
    if len(ledger.rows) < len(variants):
        summary = publish(
            "blocked",
            error=f"Quota exhausted; {len(variants) - len(ledger.rows)} pending inputs need uncached API responses.",
        )
        pd.DataFrame(ledger.rows).to_csv(
            output / "results.partial.csv", index=False, encoding="utf-8-sig"
        )
        print(
            f"CACHE-ONLY DONE: {len(ledger.rows)}/{len(variants)} complete; {cache_misses} cache misses; no HTTP requests.",
            flush=True,
        )
        return 2
    summary = publish("completed")
    pd.DataFrame(ledger.rows).to_csv(output / "results.csv", index=False, encoding="utf-8-sig")
    rule_path = (
        ROOT
        / "reports/benchmark"
        / ("summary.json" if args.robustness else "summary_original.json")
    )
    rule = json.loads(rule_path.read_text(encoding="utf-8"))
    if (
        rule["questions_sha256"] != summary["questions_sha256"]
        or rule["ground_truth_sha256"] != summary["ground_truth_sha256"]
        or rule["variants_sha256"] != summary["variants_sha256"]
    ):
        raise ValueError("Comparison contract differs from rule run")
    prior = {r["perturbation"]: r for r in rule["results"]}
    lines = [
        "# Benchmark — Gemini so với bộ luật",
        "",
        "Cùng câu hỏi, gold, snapshot, biến thể và cách chấm. Gemini llm_full tự sinh truy vấn; khác luồng web ưu tiên luật. Bộ hiệu chỉnh đã biết, không phải test độc lập.",
        "",
        "| Biến đổi | Bộ luật | Gemini | Gemini đúng/120 |",
        "|---|---:|---:|---:|",
    ]
    for r in summary["results"]:
        lines.append(
            f"| {r['label']} | {prior[r['perturbation']]['accuracy']:.1%} | {r['accuracy']:.1%} | {r['correct']}/120 |"
        )
    lines += [
        "",
        "Không ép Gemini cao hơn luật. Kết quả sinh mã sai/không chạy được vẫn tính sai; lỗi API/quota thì dừng và lưu tiến độ, không chấm các câu chưa chạy là sai. Có thể dùng lại cache, số lượt cache được ghi rõ.",
        "",
        f"Model thực tế: {', '.join(summary['model_versions'])}. Token input/output: {summary['input_tokens']}/{summary['output_tokens']}.",
    ]
    (output / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    plot_compare(output, rule, summary)
    print(f"COMPLETE {len(ledger.rows)}/{len(variants)}. Reports: {output}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
