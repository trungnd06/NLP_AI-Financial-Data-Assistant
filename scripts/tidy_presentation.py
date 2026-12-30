"""Remove editorial footer notes and add the team to the current 31-page PDF.

Works locally on the supplied PDF; saves the original under reports/build.
Requires PyMuPDF. Does not rebuild the older LaTeX presentation.
"""

import argparse
import hashlib
from pathlib import Path
import shutil

import pymupdf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PDF = ROOT / "reports/slides_ipbeja/AI_Financial_Assistant_LaTeX_INTER_v3.pdf"
TEAM = (
    ("24022991", "Lê Minh Đức"),
    ("24022473", "Nguyễn Đức Trung"),
    ("24022467", "Phạm Sỹ Toàn"),
    ("24022479", "Nguyễn Quang Trường"),
)
NAVY = (0.145, 0.208, 0.451)
PALE_BLUE = (0.76, 0.85, 0.96)
TEAM_RECT = pymupdf.Rect(38, 395, 350, 535)


def footer_notes(page):
    """Select the uniform small footer row, excluding right-aligned page numbers."""
    found = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            spans = line["spans"]
            box = pymupdf.Rect(line["bbox"])
            if (box.y0 >= 510 and box.y1 <= 529 and box.x0 < 820
                    and all("Inter" in s["font"] and abs(s["size"] - 9.4) < 0.2 for s in spans)):
                found.append((box, "".join(s["text"] for s in spans)))
    return found


def links(document):
    return [[(link.get("kind"), link.get("uri"), link.get("page"), tuple(link["from"]))
             for link in page.get_links()] for page in document]


def remove_editorial_metadata(document):
    """Remove the reference check label and the outlined metadata table."""
    removed = []
    for index, page in enumerate(document):
        text = page.get_text()
        areas = []
        if "12 / 18 CÔNG TRÌNH NGHIÊN CỨU ĐÃ KIỂM TRA" in text:
            areas.append(pymupdf.Rect(34, 73, 330, 94))
        if "Tái lập thực nghiệm và đồng bộ" in text:
            # The five-row table is vector outlines, so text search cannot find
            # its labels. The box contains its cells and glyphs only.
            areas.append(pymupdf.Rect(640, 156, 924, 277))
        for area in areas:
            page.add_redact_annot(area, fill=(1, 1, 1))
            removed.append({"page": index + 1, "rect": tuple(area)})
        if areas:
            page.apply_redactions(images=0, graphics=pymupdf.PDF_REDACT_LINE_ART_REMOVE_IF_COVERED, text=0)
    return removed


def update(pdf, output=None):
    original_bytes = pdf.read_bytes()
    signature = hashlib.sha256(original_bytes).hexdigest()
    backup = ROOT / "reports/build/presentation_cleanup" / f"original_{signature[:12]}.pdf"
    backup.parent.mkdir(parents=True, exist_ok=True)
    if not backup.exists():
        shutil.copy2(pdf, backup)
    doc = pymupdf.open(pdf)
    if len(doc) != 31 or any(tuple(page.rect) != (0, 0, 960, 540) for page in doc):
        raise ValueError("Expected the supplied 31-page, 960 x 540 presentation")
    original_links = links(doc)
    removed = []
    for index, page in enumerate(doc):
        notes = footer_notes(page)
        for box, text in notes:
            area = box + (-1, -1, 1, 1)
            page.add_redact_annot(area, fill=(1, 1, 1))
            removed.append({"page": index + 1, "text": text, "rect": tuple(area)})
        if notes:
            # Only remove text; retain images, diagrams, and the footer rule.
            page.apply_redactions(images=0, graphics=0, text=0)

    remove_editorial_metadata(doc)
    cover = doc[0]
    # Replace the existing team/date area, leaving the title and subtitle intact.
    cover.add_redact_annot(TEAM_RECT, fill=NAVY)
    cover.apply_redactions(images=0, graphics=0, text=0)
    font_dir = Path("C:/Windows/Fonts")
    regular = font_dir / "segoeui.ttf"
    semibold = font_dir / "seguisb.ttf"
    for font in (regular, semibold):
        if not font.is_file():
            raise FileNotFoundError(font)
    for name, font in (("TeamRegular", regular), ("TeamSemibold", semibold)):
        cover.insert_font(fontname=name, fontfile=str(font))
    cover.insert_text((41, 411), "Giảng viên: TS. Trần Hồng Việt", fontname="TeamSemibold", fontsize=13.5, color=(1, 1, 1))
    cover.insert_text((41, 430), "Mã học phần: INT3406 4", fontname="TeamSemibold", fontsize=13.5, color=PALE_BLUE)
    cover.insert_text((41, 451), "NHÓM 05", fontname="TeamSemibold", fontsize=13, color=PALE_BLUE)
    for index, (student_id, name) in enumerate(TEAM):
        baseline = 472 + index * 18
        cover.insert_text((41, baseline), student_id, fontname="TeamRegular", fontsize=12.8, color=PALE_BLUE)
        cover.insert_text((130, baseline), name, fontname="TeamRegular", fontsize=13.2, color=(1, 1, 1))

    output = output or pdf.with_name(pdf.stem + "_final.pdf")
    if output.resolve() == pdf.resolve():
        raise ValueError("Choose a separate output PDF to preserve the supplied original")
    doc.save(output, garbage=4, deflate=True)
    doc.close()
    with pymupdf.open(output) as checked:
        assert len(checked) == 31
        assert links(checked) == original_links, "Existing slide links changed"
        assert not any(footer_notes(page) for page in checked), "Footer notes remain"
        title = checked[0].get_text()
        assert "29/12/2026" not in title, "Old cover date remains"
        assert "Giảng viên: TS. Trần Hồng Việt" in title
        assert "Mã học phần: INT3406 4" in title
        for student_id, name in TEAM:
            assert student_id in title and name in title, f"Missing member: {name}"
    return backup, removed, output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", nargs="?", type=Path, default=DEFAULT_PDF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    original, notes, result = update(args.pdf.resolve(), args.output)
    print(f"Created {result.name}: removed {len(notes)} footer notes; added four team members.")
    print(f"Original backed up at {original.relative_to(ROOT)}")
