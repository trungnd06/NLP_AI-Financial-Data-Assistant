"""Evaluate the moderate-difficulty calibration suite with rules only (no API).

python scripts/evaluate_benchmark.py --data-root "D:/DHCN/HK5/NLP/AI_Financial_Data_Assistant" --robustness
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
from financial_assistant.evaluation.benchmark import VERSION, LEVELS, freeze
from financial_assistant.evaluation.benchmark_scoring import score
from financial_assistant.evaluation.challenge import digest
from financial_assistant.evaluation.hard_robustness import STYLES, build_variants
from financial_assistant.execution.runner import SandboxRunner
from financial_assistant.nlp.generator import TextToPandas
from financial_assistant.nlp.schema_linking.catalog import Catalog


def plot(rows, output, caption=None):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    font = Path("C:/Windows/Fonts/arial.ttf")
    if font.is_file():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(font)).get_name()
    fig, ax = plt.subplots(figsize=(10, 5.3))
    bars = ax.barh(
        [r["label"] for r in rows],
        [r["accuracy"] * 100 for r in rows],
        color="#3898c9",
        height=0.65,
    )
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_title("Benchmark — bộ luật\n120 câu mỗi loại", fontsize=14, pad=16)
    ax.set_xlabel("Tỷ lệ đúng (%)")
    ax.grid(axis="x", alpha=0.15)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    for b, r in zip(bars, rows):
        ax.text(
            b.get_width() + 1,
            b.get_y() + b.get_height() / 2,
            f"{r['accuracy'] * 100:.1f}% ({r['correct']}/120)".replace(".", ","),
            va="center",
        )
    fig.text(
        0.02,
        0.02,
        caption
        or "60 câu test cũ + 60 câu supported chuẩn hóa kỳ; bộ phát triển đã biết, không phải đánh giá độc lập.",
        fontsize=8,
        color="#555",
    )
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    for suffix in ("png", "pdf", "svg"):
        fig.savefig(output / f"robustness.{suffix}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-root", type=Path, default=ROOT)
    ap.add_argument(
        "--robustness",
        action="store_true",
        help="Run all seven conditions (840 runs), otherwise original only (120).",
    )
    args = ap.parse_args()
    started = time.perf_counter()
    version = VERSION
    qs, truths, manifest = freeze(ROOT)
    level_counts = manifest["by_level"]
    variants = build_variants(qs)
    if not args.robustness:
        variants = [v for v in variants if v["perturbation"] == "original"]
    vbytes = "".join(
        json.dumps(v, ensure_ascii=False, sort_keys=True) + "\n" for v in variants
    ).encode("utf-8")
    vpath = (
        ROOT
        / f"evaluation/questions/{version}"
        / ("robustness.jsonl" if args.robustness else "original.jsonl")
    )
    if vpath.exists() and vpath.read_bytes() != vbytes:
        raise ValueError("Frozen variants differ; use a new version")
    vpath.write_bytes(vbytes)
    print(
        f"Frozen {len(qs)} calibration questions and {len(variants)} inputs BEFORE predictions. No API.",
        flush=True,
    )
    feature = manifest["snapshot"]["feature_version"]
    folder = args.data_root.resolve() / f"data/features/{feature}"
    for name, sha in manifest["snapshot"]["files"].items():
        if digest((folder / name).read_bytes()) != sha:
            raise ValueError("Snapshot mismatch: " + name)
    data = load_analytics(args.data_root.resolve(), feature)
    frames = {
        "df": data["df"].drop(columns=["available_at", "period_end"], errors="ignore"),
        "dfy": data["dfy"],
    }
    app = yaml.safe_load((ROOT / "configs/app.yaml").read_text(encoding="utf-8"))
    qmap = {q["question_id"]: q for q in qs}
    records = []
    with SandboxRunner(frames, timeout=app["nlp"]["sandbox_timeout_seconds"]) as runner:
        engine = TextToPandas(
            frames, Catalog.from_frames(data["df"], data["companies"]), runner, llm=None
        )
        for style in STYLES if args.robustness else ["original"]:
            for v in [v for v in variants if v["perturbation"] == style]:
                q = qmap[v["question_id"]]
                a = engine.answer(v["question"], "rule_based")
                ok, reason = score(q, truths[q["question_id"]], a.action, a.value)
                records.append(
                    {
                        **v,
                        "level": q["level"],
                        "family": q["template_family_id"],
                        "expected_action": q["expected_action"],
                        "predicted_action": a.action,
                        "correct": bool(ok),
                        "reason": reason,
                        "code": a.code,
                        "error": a.error,
                        "latency_ms": a.latency_ms,
                    }
                )
            done = [r for r in records if r["perturbation"] == style]
            print(f"{STYLES[style]}: {sum(r['correct'] for r in done)}/120", flush=True)
    table = []
    for style in STYLES if args.robustness else ["original"]:
        block = [r for r in records if r["perturbation"] == style]
        table.append(
            {
                "perturbation": style,
                "label": STYLES[style],
                "questions": len(block),
                "correct": sum(r["correct"] for r in block),
                "accuracy": sum(r["correct"] for r in block) / len(block),
                "by_level": {
                    l: {
                        "questions": len([r for r in block if r["level"] == l]),
                        "correct": sum(r["correct"] for r in block if r["level"] == l),
                        "accuracy": sum(r["correct"] for r in block if r["level"] == l)
                        / level_counts[l],
                    }
                    for l in LEVELS
                },
            }
        )
    output = ROOT / "reports/benchmark"
    output.mkdir(parents=True, exist_ok=True)
    report = {
        "version": version,
        "purpose": "development/calibration, not held-out; scores are measured from execution results",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "method": "rule_based",
        "questions": len(qs),
        "runs": len(records),
        "by_level": level_counts,
        "unique_question_texts": manifest["unique_question_texts"],
        "questions_sha256": manifest["files"]["questions.jsonl"],
        "ground_truth_sha256": manifest["files"]["ground_truth.jsonl"],
        "variants_sha256": digest(vbytes),
        "snapshot": manifest["snapshot"],
        "results": table,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "runner_sha256": digest(Path(__file__).read_bytes()),
        "source_sha256": digest(
            b"".join(
                p.relative_to(ROOT).as_posix().encode() + p.read_bytes()
                for p in sorted((ROOT / "src/financial_assistant").rglob("*.py"))
            )
        ),
    }
    # Original-only runs leave a previously complete seven-style report intact.
    tag = "" if args.robustness else "_original"
    pd.DataFrame(records).to_csv(output / f"results{tag}.csv", index=False, encoding="utf-8-sig")
    (output / f"summary{tag}.json").write_bytes(
        (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    )
    if args.robustness:
        definition = "90 mục cơ bản (60 test + 30 dev) + 30 mục tổ hợp, chọn theo họ/ID/vị trí cố định, không theo đúng/sai."
        lines = [
            "# Benchmark — bộ luật",
            "",
            definition
            + " Chuẩn hóa kỳ YYYYQn thành quý n/YYYY. Đây là bộ phát triển đã biết, không phải held-out độc lập.",
            "",
            "| Biến đổi | Đúng/120 | Tỷ lệ | Nhóm cơ bản | Nhóm tổ hợp |",
            "|---|---:|---:|---:|---:|",
        ]
        for r in table:
            lines.append(
                f"| {r['label']} | {r['correct']}/120 | {r['accuracy']:.1%} | {r['by_level']['core']['accuracy']:.1%} | {r['by_level']['compositional']['accuracy']:.1%} |"
            )
        lines += [
            "",
            "![Biểu đồ](robustness.png)",
            "",
            "Mỗi câu được chấm hành động và kết quả, giữ nguyên gold.",
            "",
            f"Thời gian chấm: {report['elapsed_seconds']:.1f} giây; chỉ dùng luật, không API.",
        ]
        (output / "RESULTS.md").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
        plot(
            table,
            output,
            caption=f"{level_counts['core']} mục cơ bản + {level_counts['compositional']} mục tổ hợp; bộ hiệu chỉnh đã biết, không phải test độc lập.",
        )
    print(f"Finished in {time.perf_counter() - started:.1f}s. Reports: {output}", flush=True)


if __name__ == "__main__":
    main()
