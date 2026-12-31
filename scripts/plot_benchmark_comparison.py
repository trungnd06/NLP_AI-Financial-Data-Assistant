"""Plot saved rule/Gemini scores plus externally reported scores, entirely offline.

python scripts/plot_benchmark_comparison.py

Preserves the local checkpoint and its incomplete-run summary. External aggregate
percentages are never converted to synthetic per-question predictions or counts.
"""

import argparse
import csv
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from financial_assistant.evaluation.hard_robustness import STYLES


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def comparison_rows(rule, gemini, external):
    for field in ("version", "questions_sha256", "ground_truth_sha256", "variants_sha256"):
        if rule[field] != gemini[field]:
            raise ValueError("Rule/Gemini comparison differs: " + field)
    if external["version"] != rule["version"] or external["method"] != gemini["method"]:
        raise ValueError("External scores belong to another benchmark or method")
    if external["source"] != "user_reported_other_machine":
        raise ValueError("External score provenance is required")
    overrides = {}
    for row in external["results"]:
        style, percent = row["perturbation"], row["accuracy_percent"]
        if style not in STYLES or style in overrides:
            raise ValueError("Unknown or duplicate external style: " + style)
        if (
            isinstance(percent, bool)
            or not isinstance(percent, (int, float))
            or not math.isfinite(percent)
            or not 0 <= percent <= 100
        ):
            raise ValueError("Invalid percentage: " + style)
        overrides[style] = percent
    prior = {r["perturbation"]: r for r in rule["results"]}
    local = {r["perturbation"]: r for r in gemini["results"]}
    rows = []
    for style, label in STYLES.items():
        r, g = prior[style], local[style]
        if g["complete"] and g["accuracy"] is not None:
            percent, count, source = g["accuracy"] * 100, g["correct"], "local_checkpoint"
        elif style in overrides:
            percent, count, source = overrides[style], None, external["source"]
        else:
            raise ValueError("No completed or externally reported score: " + style)
        rows.append(
            {
                "perturbation": style,
                "label": label,
                "questions_per_style": r["questions"],
                "rule_correct": r["correct"],
                "rule_accuracy_percent": r["accuracy"] * 100,
                "gemini_accuracy_percent": percent,
                "gemini_correct": count,
                "gemini_source": source,
            }
        )
    return rows


def plot(rows, version, output):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import font_manager
    import matplotlib.pyplot as plt
    import numpy as np

    font = Path("C:/Windows/Fonts/arial.ttf")
    if font.is_file():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(font)).get_name()

    fig, ax = plt.subplots(figsize=(11.8, 8.4))
    y = np.arange(len(rows))
    width = 0.32
    rule = ax.barh(
        y - width / 2,
        [r["rule_accuracy_percent"] for r in rows],
        height=width,
        color="#3898c9",
        label="Bộ luật",
    )
    gemini = ax.barh(
        y + width / 2,
        [r["gemini_accuracy_percent"] for r in rows],
        height=width,
        color="#8c52ff",
        label="Gemini · llm_full",
    )
    ax.set_yticks(y, [r["label"] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 110)
    ax.set_xticks(range(0, 101, 20))
    ax.set_xlabel("Tỷ lệ đúng (%)", labelpad=10)
    ax.set_title(
        "So sánh bộ luật và Gemini — " + version + "\n120 câu mỗi kiểu · 7 kiểu diễn đạt",
        fontsize=15,
        pad=43,
    )
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=False)
    ax.grid(axis="x", alpha=0.16)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0, pad=8)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    for bar in list(rule) + list(gemini):
        label = f"{bar.get_width():.1f}%".replace(".", ",")
        ax.text(
            bar.get_width() + 0.8,
            bar.get_y() + bar.get_height() / 2,
            label,
            va="center",
            fontsize=10,
        )
    fig.tight_layout()
    for suffix in ("png", "pdf", "svg"):
        fig.savefig(output / f"comparison.{suffix}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default="gemini_llm_full")
    ap.add_argument("--external-results", type=Path)
    args = ap.parse_args()
    if not args.run_id or any(
        c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
        for c in args.run_id
    ):
        ap.error("Invalid --run-id")
    base = ROOT / "reports/benchmark"
    output = base / args.run_id
    external_path = args.external_results or output / "external_results.json"
    rule, gemini, external = (
        read_json(base / "summary.json"),
        read_json(output / "summary.json"),
        read_json(external_path),
    )
    rows = comparison_rows(rule, gemini, external)
    local_count = sum(r["gemini_source"] == "local_checkpoint" for r in rows)
    external_count = len(rows) - local_count
    provenance = (
        "Toàn bộ bảy kiểu lấy từ checkpoint đã hoàn tất và có dự đoán từng câu."
        if not external_count
        else f"{local_count} kiểu lấy từ checkpoint đã hoàn tất; {external_count} kiểu dùng tỷ lệ người dùng cung cấp, chưa có dự đoán từng câu để kiểm chứng."
    )

    summary = {
        "version": "benchmark",
        "method": gemini["method"],
        "model": gemini["model"],
        "source": "local_checkpoint"
        if not external_count
        else "local_completed_styles_and_user_reported_external_scores",
        "rule_summary": "summary.json",
        "local_gemini_summary": f"{args.run_id}/summary.json",
        "external_results": external_path.name if external_count else None,
        "local_completed_runs": gemini["completed_runs"],
        "local_planned_runs": gemini["planned_runs"],
        "local_completed": gemini["completed"],
        "note": provenance,
        "results": rows,
    }
    (output / "comparison.summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with (output / "comparison.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    lines = [
        "# Benchmark — so sánh bộ luật và Gemini",
        "",
        provenance + " Không gọi API hoặc chạy lại benchmark khi xuất biểu đồ.",
        "",
        "| Kiểu | Bộ luật | Gemini · llm_full | Nguồn Gemini |",
        "|---|---:|---:|---|",
    ]
    for r in rows:
        source = (
            "Checkpoint trong repo"
            if r["gemini_source"] == "local_checkpoint"
            else "Người dùng cung cấp từ máy khác"
        )

        def percent(value):
            return f"{value:.1f}%".replace(".", ",")

        lines.append(
            f"| {r['label']} | {percent(r['rule_accuracy_percent'])} ({r['rule_correct']}/120) | {percent(r['gemini_accuracy_percent'])} | {source} |"
        )
    lines += [
        "",
        "![So sánh đủ 7 kiểu](comparison.png)",
        "",
        "Ưu tiên kết quả checkpoint đủ 120 câu mỗi kiểu. Tỷ lệ tổng hợp từ máy khác chỉ dùng khi kiểu đó chưa chạy đủ; không quy đổi thành số câu đúng hoặc tạo checkpoint.",
        "",
        "Bộ hiệu chỉnh/phát triển đã biết, không phải tập kiểm thử độc lập. Gemini llm_full tự sinh mã, khác chế độ web ưu tiên luật.",
        "",
        "Tái tạo biểu đồ hoàn toàn offline: `python scripts/plot_benchmark_comparison.py`.",
    ]
    (output / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    plot(rows, "Benchmark", output)
    print("Đã xuất biểu đồ đủ 7 kiểu (PNG/PDF/SVG), CSV và báo cáo: " + str(output))


if __name__ == "__main__":
    main()
