"""Audit saved Gemini predictions and export an explicitly incomplete comparison without API calls."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
from financial_assistant.evaluation.benchmark_scoring import read_jsonl, score
from financial_assistant.execution.runner import decode_value


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default="gemini_llm_full")
    args = ap.parse_args()
    if not args.run_id or any(
        c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
        for c in args.run_id
    ):
        ap.error("Invalid --run-id")
    base = ROOT / "reports/benchmark"
    folder = base / args.run_id
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    rows = read_jsonl(folder / "checkpoint.jsonl")
    rule = json.loads((base / "summary.json").read_text(encoding="utf-8"))
    qs = {
        q["question_id"]: q
        for q in read_jsonl(ROOT / "evaluation/questions/benchmark/questions.jsonl")
    }
    truths = {
        t["question_id"]: t
        for t in read_jsonl(ROOT / "evaluation/questions/benchmark/ground_truth.jsonl")
    }
    assert len(rows) == summary["completed_runs"]
    assert len({(r["question_id"], r["perturbation"]) for r in rows}) == len(rows)
    for r in rows:
        value = (
            decode_value(r["predicted_result"]) if r.get("predicted_result") is not None else None
        )
        correct, reason = score(
            qs[r["question_id"]], truths[r["question_id"]], r["predicted_action"], value
        )
        if bool(correct) != r["correct"]:
            raise ValueError("Stored score does not reproduce: " + r["question_id"])
        if r["run_signature"] != summary["run_signature"]:
            raise ValueError("Checkpoint signature differs")
    for field in ("questions_sha256", "ground_truth_sha256", "variants_sha256"):
        if rule[field] != summary[field]:
            raise ValueError("Rule/Gemini contracts differ: " + field)
    prior = {r["perturbation"]: r for r in rule["results"]}
    complete = summary["completed"]
    suffix = "" if complete else ".partial"
    pd.DataFrame(rows).to_csv(folder / f"results{suffix}.csv", index=False, encoding="utf-8-sig")
    lines = [
        "# Benchmark — so sánh Gemini với bộ luật",
        "",
        f"**Trạng thái: {'hoàn thành' if complete else 'CHƯA HOÀN THÀNH — API hết quota trong ngày'}. Đã lưu {len(rows)}/{summary['planned_runs']} lượt.**",
        "",
        "Gemini `llm_full` tự sinh mã, khác chế độ web ưu tiên luật. Cùng đầu vào, snapshot, gold và cách chấm. Bộ hiệu chỉnh đã biết, không phải held-out độc lập.",
        "",
        "| Biến đổi | Bộ luật (đủ 120) | Gemini | Tiến độ Gemini |",
        "|---|---:|---:|---:|",
    ]
    for block in summary["results"]:
        point = f"{block['accuracy']:.1%}" if block["complete"] else "Chưa đủ dữ liệu"
        lines.append(
            f"| {block['label']} | {prior[block['perturbation']]['accuracy']:.1%} | {point} | {block['completed']}/{block['questions']} |"
        )
    lines += [
        "",
        "Chỉ so sánh phần đã đủ 120 mục mỗi kiểu. Không coi các lượt chưa chạy là sai và không công bố điểm Gemini của toàn bộ bảy kiểu khi chưa xong.",
        "",
        f"Có {summary['cache_hits']} lượt completion dùng cache khớp chính xác. Tổng token logic input/output gồm cả phản hồi phát lại: {summary['input_tokens']}/{summary['output_tokens']}; không phải số token tính phí thực tế. Không dùng khóa mới hoặc gọi thêm API trong bước xuất báo cáo này.",
        "",
        f"Đã kiểm tra lại từng kết quả lưu: {len(rows)} lượt tái lập cùng giá trị đúng/sai từ predicted_result, không chỉ tin số trong summary.",
        "",
        "## Tiếp tục khi quota được cấp lại",
        "",
        "Chạy lại cùng lệnh bên dưới; checkpoint bỏ qua các lượt đã hoàn thành, không chạy lại từ đầu:",
        "",
        "```powershell",
        'python scripts/evaluate_gemini.py --robustness --allow-network --data-root "D:\\DHCN\\HK5\\NLP\\AI_Financial_Data_Assistant" --env-root "D:\\DHCN\\HK5\\NLP\\AI_Financial_Data_Assistant"',
        "```",
        "",
        "Cache-only không gọi mạng: thay `--allow-network` bằng `--cache-only`. Tất cả đầu vào chưa có phản hồi cache vẫn để pending.",
    ]
    (folder / f"RESULTS{suffix}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    finished = [b for b in summary["results"] if b["complete"]]
    if finished:
        spec = importlib.util.spec_from_file_location(
            "gemini_comparison_export", ROOT / "scripts/evaluate_gemini.py"
        )
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        view = {**summary, "results": finished}
        plot_folder = folder if complete else folder / "partial"
        plot_folder.mkdir(parents=True, exist_ok=True)
        if not complete:
            view["version"] = "Benchmark" + f" · CHƯA ĐỦ ({len(rows)}/{summary['planned_runs']})"
        cli.plot_compare(plot_folder, rule, view)
    print(
        json.dumps(
            {
                "audited_rows": len(rows),
                "planned_runs": summary["planned_runs"],
                "complete": complete,
                "completed_styles": len(finished),
                "report": str(folder / f"RESULTS{suffix}.md"),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
