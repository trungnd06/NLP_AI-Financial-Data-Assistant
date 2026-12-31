"""Run the old seven-bar robustness experiment on all 120 hard questions (840 offline rule runs).

python scripts/run_hard_robustness.py --data-root "D:/DHCN/HK5/NLP/AI_Financial_Data_Assistant"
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
from financial_assistant.evaluation.challenge import VERSION, digest, score, TRACKS
from financial_assistant.evaluation.hard_robustness import STYLES, freeze_variants
from financial_assistant.execution.runner import SandboxRunner
from financial_assistant.nlp.generator import TextToPandas
from financial_assistant.nlp.schema_linking.catalog import Catalog


def plot(rows, output):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    font = Path("C:/Windows/Fonts/arial.ttf")
    if font.is_file():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(font)).get_name()
    names = [r["label"] for r in rows]
    values = [r["accuracy"] * 100 for r in rows]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    fig.patch.set_facecolor("white")
    bars = ax.barh(names, values, color="#3898c9", height=0.64)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Tỷ lệ đúng (%) · đủ hành động và kết quả")
    ax.set_title(
        "Hiểu tiếng Việt đời thường — benchmark khó\n120 câu mỗi loại · rule_based · 840 lượt",
        fontsize=14,
        pad=16,
    )
    for bar, r in zip(bars, rows):
        ax.text(
            bar.get_width() + 1,
            bar.get_y() + bar.get_height() / 2,
            f"{r['accuracy'] * 100:.1f}% ({r['correct']}/{r['questions']})".replace(".", ","),
            va="center",
            fontsize=10,
        )
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", alpha=0.15)
    ax.set_axisbelow(True)
    fig.text(
        0.02,
        0.025,
        "Bộ tự biên soạn, gold giữ nguyên; có lỗi đọc YYYYQn và phép tính chưa hỗ trợ. Không phải điểm Gemini.",
        fontsize=8,
        color="#555555",
    )
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    for suffix in ("png", "pdf", "svg"):
        fig.savefig(output / f"robustness.{suffix}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    started = time.perf_counter()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-root", type=Path, default=ROOT)
    args = ap.parse_args()
    qdir = ROOT / f"evaluation/questions/{VERSION}"
    manifest = json.loads((qdir / "manifest.json").read_text(encoding="utf-8"))
    for name, sha in manifest["files"].items():
        if digest((qdir / name).read_bytes()) != sha:
            raise ValueError("Frozen input hash mismatch: " + name)
    questions = [
        json.loads(x) for x in (qdir / "challenge.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    truths = {
        q["question_id"]: q
        for q in [
            json.loads(x)
            for x in (qdir / "ground_truth.jsonl").read_text(encoding="utf-8").splitlines()
        ]
    }
    variants, vmanifest = freeze_variants(qdir / "robustness", questions, manifest)
    print(f"Frozen {len(variants)} inputs BEFORE predictions; rule_based only, no API.", flush=True)
    app = yaml.safe_load((ROOT / "configs/app.yaml").read_text(encoding="utf-8"))
    feature = manifest["snapshot"]["feature_version"]
    feature_dir = args.data_root.resolve() / f"data/features/{feature}"
    for name, sha in manifest["snapshot"]["files"].items():
        if digest((feature_dir / name).read_bytes()) != sha:
            raise ValueError("Snapshot mismatch: " + name)
    data = load_analytics(args.data_root.resolve(), feature)
    frames = {
        "df": data["df"].drop(columns=["available_at", "period_end"], errors="ignore"),
        "dfy": data["dfy"],
    }
    engine_questions = {q["question_id"]: q for q in questions}
    records = []
    with SandboxRunner(frames, timeout=app["nlp"]["sandbox_timeout_seconds"]) as runner:
        engine = TextToPandas(
            frames, Catalog.from_frames(data["df"], data["companies"]), runner, llm=None
        )
        for style in STYLES:
            for v in [v for v in variants if v["perturbation"] == style]:
                q = engine_questions[v["question_id"]]
                a = engine.answer(v["question"], "rule_based")
                correct, reason = score(q, truths[q["question_id"]], a.action, a.value)
                records.append(
                    {
                        **v,
                        "family": q["template_family_id"],
                        "track": q["track"],
                        "expected_action": q["expected_action"],
                        "predicted_action": a.action,
                        "correct": bool(correct),
                        "reason": reason,
                        "error": a.error,
                        "code": a.code,
                        "latency_ms": a.latency_ms,
                    }
                )
            print(
                f"{STYLES[style]}: {sum(r['correct'] for r in records if r['perturbation'] == style)}/{len(questions)}",
                flush=True,
            )
    frame = pd.DataFrame(records)
    base = frame.loc[frame.perturbation.eq("original")].set_index("question_id").correct
    table = []
    for style, label in STYLES.items():
        block = frame.loc[frame.perturbation.eq(style)]
        paired = block.set_index("question_id").correct.reindex(base.index)
        table.append(
            {
                "perturbation": style,
                "label": label,
                "questions": len(block),
                "correct": int(block.correct.sum()),
                "accuracy": float(block.correct.mean()),
                "changed_questions": int(block.changed.sum()),
                "lost_vs_original": int((base & ~paired).sum()),
                "gained_vs_original": int((~base & paired).sum()),
                "by_track": {
                    t: {
                        "questions": len(block.loc[block.track.eq(t)]),
                        "correct": int(block.loc[block.track.eq(t), "correct"].sum()),
                        "accuracy": float(block.loc[block.track.eq(t), "correct"].mean()),
                    }
                    for t in TRACKS
                },
            }
        )
    output = ROOT / f"reports/benchmarks/{VERSION}/robustness"
    output.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output / "results.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame([{k: v for k, v in r.items() if k != "by_track"} for r in table]).to_csv(
        output / "accuracy.csv", index=False, encoding="utf-8-sig"
    )
    summary = {
        "benchmark_version": VERSION,
        "method": "rule_based",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "questions": len(questions),
        "runs": len(records),
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "inputs": vmanifest,
        "snapshot": manifest["snapshot"],
        "results": table,
        "source_sha256": digest(
            b"".join(
                p.relative_to(ROOT).as_posix().encode() + p.read_bytes()
                for p in sorted((ROOT / "src/financial_assistant").rglob("*.py"))
            )
        ),
        "runner_sha256": digest(Path(__file__).read_bytes()),
        "limitations": "Locally authored, correlated families. Automated guards check symbols/numbers/operators, not full semantic equivalence. Original ISO-period parsing failures persist. Descriptive rates, not independent-sample significance or Gemini accuracy.",
    }
    (output / "summary.json").write_bytes(
        (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    )
    lines = [
        "# Độ bền tiếng Việt trên benchmark khó",
        "",
        "120 câu × 7 kiểu = 840 lượt, chỉ dùng rule_based; không gọi API. Gold và cách chấm của nlp_hard_v1 giữ nguyên.",
        "",
        "| Kiểu biến đổi | Đúng / 120 | Tỷ lệ đúng | Câu có thay đổi chữ | Đúng→sai | Sai→đúng |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in table:
        lines.append(
            f"| {r['label']} | {r['correct']}/120 | {r['accuracy']:.1%} | {r['changed_questions']} | {r['lost_vs_original']} | {r['gained_vs_original']} |"
        )
    lines += [
        "",
        "![Biểu đồ](robustness.png)",
        "",
        "## Cách đọc",
        "- Câu gốc là nguyên bản bộ khó đã đóng băng, không phải bản đối chứng đổi YYYYQn. Cùng một lỗi đọc kỳ có thể xuất hiện ở nhiều kiểu nhiễu.",
        "- Tất cả 120 câu đều được đo cho mỗi kiểu, kể cả khi phép biến đổi không thay đổi chữ. Cột số câu thay đổi giúp nhận biết điều này.",
        "- Có thể tăng hoặc giảm điểm do cách biến đổi kích hoạt các nhánh parser khác nhau; không ép tỷ lệ giảm đều.",
        "- Bộ mới gồm 60 supported, 36 frontier và 24 abstention; summary.json có tỷ lệ từng nhóm cho từng kiểu.",
        "- Các câu trong một họ có tương quan. Không diễn giải như 840 câu độc lập hoặc độ chính xác Gemini.",
        "- Kiểm tra tự động giữ nguyên số, dấu so sánh, ký hiệu 3 ký tự; chưa có người độc lập duyệt toàn bộ biến thể để xác nhận nghĩa.",
        "- Bộ cũ 99–100% được giữ lại; bộ mới dùng câu hỏi và scorer chặt hơn nên không coi chênh lệch là tác động riêng của nhiễu.",
        "",
        f"Thời gian đo và ghi CSV: {summary['elapsed_seconds']:.1f} giây (chưa tính vẽ biểu đồ).",
        "",
    ]
    (output / "RESULTS.md").write_bytes(("\n".join(lines)).encode("utf-8"))
    plot(table, output)
    print(
        json.dumps(
            [{k: r[k] for k in ("label", "correct", "accuracy")} for r in table],
            ensure_ascii=False,
            indent=2,
        )
    )
    print(f"Total wall time: {time.perf_counter() - started:.1f}s; outputs: {output}", flush=True)


if __name__ == "__main__":
    main()
