"""Insert one evidence slide after the history ablation, using saved results only.

No evaluation, model loading, fitting, mining, bootstrap rerun, or API calls.
The source PDF is preserved. Requires PyMuPDF and ReportLab.
"""

import argparse
import csv
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import shutil

import pymupdf
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
SLIDES = ROOT / "reports/slides_ipbeja"
SOURCE = SLIDES / "AI_Financial_Assistant_LaTeX_INTER_v3_final.pdf"
OUTPUT = SLIDES / "AI_Financial_Assistant_LaTeX_INTER_v3_with_experiments.pdf"
EVIDENCE = SLIDES / "risk_history_experiment.json"
TITLE = "Thực nghiệm đối chứng: giá trị của lịch sử 4 quý"
NAVY, BLUE, PINK, MUTED = "#253573", "#389bd2", "#de348e", "#64748b"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def saved_evidence(results):
    metrics_path, delta_path, manifest_path = [results / name for name in (
        "risk_metrics.csv", "ablation_deltas.csv", "manifest.json")]
    metrics = {row["method_id"]: row for row in read_csv(metrics_path)}
    deltas = {row["comparison"]: row for row in read_csv(delta_path)}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    config = json.loads((ROOT / "artifacts/manifests/risk_519_v3/comparison_registry.json").read_text(encoding="utf-8"))
    assert manifest["risk_version"] == config["risk_version"] == "risk_519_v3"
    assert manifest["registry"]["methods"] == config["methods"], "Saved result/config mismatch"
    comparisons = []
    for a, b in (("B1", "B0"), ("B1", "P0"), ("B2", "B1")):
        row = deltas[f"{a} − {b}"]
        delta = float(row["delta_pr_auc"])
        assert abs(delta - (float(metrics[a]["pr_auc"]) - float(metrics[b]["pr_auc"]))) < 1e-12
        comparisons.append({"a": a, "b": b, "delta": delta,
                            "ci_low": float(row["ci_low"]), "ci_high": float(row["ci_high"])})
    return {
        "risk_version": "risk_519_v3", "metric": "average_precision",
        "samples": manifest["test_samples"], "companies": manifest["test_companies"],
        "positives": manifest["positives"], "bootstrap_resamples": 1000,
        "bootstrap_unit": "company", "selected_method": manifest["selected"],
        "methods": [{"id": name, "pr_auc": float(metrics[name]["pr_auc"])}
                    for name in ("P0", "B0", "B1", "B2")],
        "comparisons": comparisons,
        "sources": [{"path": f"evaluation/results/risk_519_v3/final/{p.name}", "sha256": digest(p)}
                    for p in (metrics_path, delta_path, manifest_path)],
        "model_calls": 0, "experiments_rerun": False,
    }


def figure(evidence):
    """One vector PDF page matching the current navy/cyan presentation."""
    font_dir = Path("C:/Windows/Fonts")
    pdfmetrics.registerFont(TTFont("Evidence-Regular", str(font_dir / "segoeui.ttf")))
    pdfmetrics.registerFont(TTFont("Evidence-Bold", str(font_dir / "seguisb.ttf")))
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=(960, 540))

    def rect(x, top, width, height, color, radius=0):
        c.setFillColor(HexColor(color))
        if radius:
            c.roundRect(x, 540-top-height, width, height, radius, fill=1, stroke=0)
        else:
            c.rect(x, 540-top-height, width, height, fill=1, stroke=0)

    def text(value, x, baseline, size=15, color=NAVY, bold=False, max_width=None):
        font = "Evidence-Bold" if bold else "Evidence-Regular"
        if max_width is not None and pdfmetrics.stringWidth(value, font, size) > max_width:
            raise ValueError(f"Text exceeds its column: {value}")
        c.setFillColor(HexColor(color))
        c.setFont(font, size)
        c.drawString(x, 540-baseline, value)

    def number(value, signed=False):
        return (f"{value:+.3f}" if signed else f"{value:.3f}").replace(".", ",")

    rect(0, 0, 960, 540, "#ffffff")
    rect(0, 0, 960, 65, NAVY)
    text(TITLE, 35, 43, size=26, color="#ffffff", bold=True, max_width=890)
    rect(36, 79, 22, 1.5, PINK)
    text("09 / THỰC NGHIỆM ĐỐI CHỨNG · VAI TRÒ ĐẶC TRƯNG LỊCH SỬ", 65, 85,
         size=11, color=BLUE, bold=True, max_width=850)
    rect(36, 104, 888, 37, "#f1f5fb", radius=6)
    total, positive = evidence["samples"], evidence["positives"]
    summary = (f"Cùng tập test: {total:,} cửa sổ · {evidence['companies']} doanh nghiệp · "
               f"{positive} ca khởi phát ({positive/total*100:.1f}%)").replace("1,216", "1.216").replace("2.7%", "2,7%")
    text(summary, 51, 129, size=16, max_width=858)
    text("Cấu hình và kết quả trên test", 36, 166, size=17, bold=True, max_width=470)
    text("Chênh lệch PR-AUC · KTC 95%", 530, 166, size=16.5, bold=True, max_width=394)

    rect(36, 180, 470, 30, NAVY)
    for label, x in (("Mô hình", 46), ("Thông tin sử dụng", 112), ("PR-AUC", 430)):
        text(label, x, 200, size=13, color="#ffffff", bold=True)
    descriptions = {
        "P0": "Luật lỗ ở quý gần nhất",
        "B0": "Hồi quy logistic · quý gần nhất",
        "B1": "Hồi quy logistic · lịch sử 4 quý",
        "B2": "B1 + mẫu tuần tự phổ biến",
    }
    for i, row in enumerate(evidence["methods"]):
        top = 210 + i*44
        rect(36, top, 470, 44, "#eaf4fb" if row["id"] == "B1" else ("#f7f9fc" if i%2 == 0 else "#ffffff"))
        text(row["id"], 47, top+28, size=16, bold=True)
        text(descriptions[row["id"]], 112, top+28, size=14, max_width=306)
        text(number(row["pr_auc"]), 432, top+28, size=16, bold=True)
    rect(36, 401, 470, 63, "#f1f5fb", radius=6)
    text("B0 và B1 cùng họ mô hình và giao thức chọn tham số;", 48, 425, size=14, max_width=446)
    text("đối chiếu đầu vào quý gần nhất với lịch sử 4 quý.", 48, 447, size=14, max_width=446)

    labels = ("B1 − B0: lịch sử 4 quý so với 1 quý",
              "B1 − P0: lịch sử so với luật lỗ quý",
              "B2 − B1: thêm mẫu tuần tự phổ biến")
    for i, row in enumerate(evidence["comparisons"]):
        top = 180 + i*84
        accent = BLUE if i < 2 else MUTED
        rect(530, top, 394, 76, "#eff7fc" if i < 2 else "#f3f4f7", radius=6)
        rect(530, top+8, 3, 60, accent)
        text(labels[i], 544, top+20, size=14.2, bold=True, max_width=366)
        text(number(row["delta"], signed=True), 544, top+49, size=24, color=accent, bold=True)
        ci = f"[{number(row['ci_low'], signed=True)}; {number(row['ci_high'], signed=True)}]"
        text(ci, 686, top+47, size=16, color=accent, bold=True, max_width=224)
        text("KTC nằm trên 0" if row["ci_low"] > 0 else "KTC chứa 0: chưa xác nhận cải thiện",
             544, top+66, size=13.4, color=MUTED, max_width=366)
    text("Bootstrap ghép cặp 1.000 lần,", 530, 445, size=14.5, color=MUTED)
    text("lấy mẫu theo doanh nghiệp.", 530, 465, size=14.5, color=MUTED)
    text("Lịch sử 4 quý có cải thiện; lợi ích thêm mẫu chưa được xác nhận rõ.",
         36, 497, size=17.5, bold=True, max_width=888)
    rect(36, 535, 888, .6, "#d9e1ef")
    text("22 / 26", 868, 523.5, size=9.5, color=MUTED)
    c.showPage()
    c.save()
    return buffer.getvalue()


def footer_number(page):
    found = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                if span["bbox"][0] > 820 and span["bbox"][1] > 500:
                    match = re.fullmatch(r"(\d+) / 25", span["text"])
                    if match:
                        found.append((span, int(match[1])))
    return found


def update(source, output, evidence):
    doc = pymupdf.open(source)
    if len(doc) != 31 or any(TITLE in p.get_text() for p in doc):
        raise ValueError("Expected the 31-page presentation, without the added evidence slide")
    anchors = [i for i, page in enumerate(doc) if "Ablation: giá trị" in page.get_text()]
    assert anchors == [23], "Could not uniquely locate the history ablation slide"
    insert_at = anchors[0]+1
    original_links = [page.get_links() for page in doc]
    backup = ROOT / "reports/build/risk_history_slide" / f"before_{digest(source)[:12]}.pdf"
    backup.parent.mkdir(parents=True, exist_ok=True)
    if not backup.exists():
        shutil.copy2(source, backup)
    renumbered = []
    for i, page in enumerate(doc):
        entries = footer_number(page)
        for span, number in entries:
            page.add_redact_annot(pymupdf.Rect(span["bbox"])+(-1,-1,1,1), fill=False)
        if entries:
            page.apply_redactions(images=0, graphics=0, text=0)
            page.insert_font(fontname="SlideCount", fontfile="C:/Windows/Fonts/segoeui.ttf")
        for span, number in entries:
            color = span["color"]
            rgb = tuple(((color >> shift) & 255)/255 for shift in (16,8,0))
            new = number+(i >= insert_at)
            page.insert_text(span["origin"], f"{new} / 26", fontsize=9.5, fontname="SlideCount", color=rgb)
            renumbered.append({"original_page":i+1,"number":new})
    with pymupdf.open(stream=figure(evidence), filetype="pdf") as added:
        doc.insert_pdf(added, start_at=insert_at)
    doc.save(output, garbage=4, deflate=True)
    doc.close()
    with pymupdf.open(output) as check:
        assert len(check) == 32 and TITLE in check[insert_at].get_text()
        assert len(renumbered) == 25
        for old, links in enumerate(original_links):
            now = old+(old >= insert_at)
            assert [(v.get("kind"),v.get("uri")) for v in check[now].get_links()] == [
                (v.get("kind"),v.get("uri")) for v in links], "Existing links changed"
    return {"source":source.relative_to(ROOT).as_posix(), "output":output.relative_to(ROOT).as_posix(),
            "pages":32, "inserted_pdf_page":insert_at+1, "inserted_slide_number":"22 / 26",
            "backup":backup.relative_to(ROOT).as_posix(), "renumbered":renumbered,
            "all_original_links_preserved":True, "model_calls":0, "experiments_rerun":False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--results-dir", type=Path)
    args = parser.parse_args()
    if args.results_dir:
        evidence = saved_evidence(args.results_dir)
        EVIDENCE.write_text(json.dumps(evidence, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    else:
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    validation = update(args.source.resolve(), args.output.resolve(), evidence)
    target = SLIDES / "risk_history_slide_validation.json"
    target.write_text(json.dumps(validation, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(f"Inserted page {validation['inserted_pdf_page']}; {validation['pages']} pages total. No experiments rerun.")


if __name__ == "__main__":
    main()
