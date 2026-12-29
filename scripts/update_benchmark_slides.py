"""Refresh benchmark pages in the existing 20-page PDF using saved results only.

python scripts/update_benchmark_slides.py

Requires the project's report extras. No model calls, evaluation, training or
network requests are performed. The original PDF is backed up under reports/build.
"""

import argparse
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SLIDES = ROOT / 'reports/slides_ipbeja'
BUILD = ROOT / 'reports/build/slides_update'
REPLACED = (9, 10, 11, 18)
DEMO_URL = 'https://drive.google.com/drive/folders/1TdxeB6PnHxbPp41MiHFdtqfELxsBniI2?usp=sharing'
WEB_URL = 'https://ai-financial-assistant-us.onrender.com/'
UPDATED = (*REPLACED, 20)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def percent(value):
    return f'{value:.1f}%'.replace('.', ',')


def load_results():
    folder = ROOT / 'reports/benchmark'
    rule = json.loads((folder / 'summary.json').read_text(encoding='utf-8'))
    comparison = json.loads((folder / 'gemini_llm_full/comparison.summary.json').read_text(encoding='utf-8'))
    rows = comparison['results']
    if rule['version'] != 'benchmark' or comparison['version'] != 'benchmark' or len(rows) != 7:
        raise ValueError('Expected seven current benchmark styles')
    prior = {r['perturbation']: r for r in rule['results']}
    if len({r['perturbation'] for r in rows}) != 7:
        raise ValueError('Duplicate benchmark styles')
    for r in rows:
        saved = prior[r['perturbation']]
        if r['questions_per_style'] != 120 or abs(r['rule_accuracy_percent'] - saved['accuracy'] * 100) > 1e-9:
            raise ValueError('Comparison does not match saved rule scores')
    return rule, rows


def charts(rows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    import numpy as np

    font = Path('C:/Windows/Fonts/arial.ttf')
    if font.is_file():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams['font.family'] = font_manager.FontProperties(fname=str(font)).get_name()
    plt.rcParams.update({'font.size': 14, 'pdf.fonttype': 42, 'svg.fonttype': 'none'})
    resources = SLIDES / 'resources'
    resources.mkdir(parents=True, exist_ok=True)
    for name, compare in [('benchmark_rule', False), ('benchmark_comparison', True)]:
        fig, ax = plt.subplots(figsize=(10.6, 5.65))
        y = np.arange(len(rows))
        rv = [r['rule_accuracy_percent'] for r in rows]
        bars = list(ax.barh(y - .17 if compare else y, rv, height=.32 if compare else .60,
                            color='#3898c9', label='Bộ luật'))
        if compare:
            bars += list(ax.barh(y + .17, [r['gemini_accuracy_percent'] for r in rows],
                                 height=.32, color='#8c52ff', label='Gemini · llm_full'))
            ax.legend(loc='lower center', bbox_to_anchor=(.51, 1.01), ncol=2, frameon=False, fontsize=13)
        ax.set_yticks(y, [r['label'] for r in rows])
        ax.invert_yaxis()
        ax.set_xlim(0, 109)
        ax.set_xticks(range(0, 101, 20))
        ax.set_xlabel('Tỷ lệ đúng (%)', labelpad=8)
        ax.grid(axis='x', color='#e3e7ef', linewidth=.8)
        ax.set_axisbelow(True)
        ax.tick_params(axis='y', length=0, pad=8, labelsize=13)
        ax.tick_params(axis='x', labelsize=12)
        for side in ('top', 'right', 'left'):
            ax.spines[side].set_visible(False)
        ax.spines['bottom'].set_color('#b7c0d1')
        for bar in bars:
            ax.text(bar.get_width() + .9, bar.get_y() + bar.get_height() / 2,
                    percent(bar.get_width()), va='center', fontsize=12.5, color='#24314e')
        fig.tight_layout(pad=.7)
        for ext in ('pdf', 'png'):
            fig.savefig(resources / f'{name}.{ext}', dpi=200, bbox_inches='tight', facecolor='white')
        plt.close(fig)


def replacement_pages(width, height, rows):
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.colors import HexColor, white
    from reportlab.platypus import Paragraph
    from reportlab.lib.styles import ParagraphStyle

    fonts = Path('C:/Windows/Fonts')
    normal, bold = fonts / 'segoeui.ttf', fonts / 'seguisb.ttf'
    if not normal.is_file() or not bold.is_file():
        normal, bold = fonts / 'arial.ttf', fonts / 'arialbd.ttf'
    pdfmetrics.registerFont(TTFont('Slide-Regular', str(normal)))
    pdfmetrics.registerFont(TTFont('Slide-Bold', str(bold)))
    pdfmetrics.registerFontFamily('Slide-Regular', normal='Slide-Regular', bold='Slide-Bold')
    blue, ink, muted = '#25346f', '#24314e', '#69738b'
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=(width, height))
    body = ParagraphStyle('body', fontName='Slide-Regular', fontSize=20, leading=29, textColor=HexColor(ink))

    def text(value, x, top, w, size=20, color=ink, bold=False):
        style = ParagraphStyle('text', parent=body, fontSize=size, leading=size * 1.42,
                               textColor=HexColor(color), fontName='Slide-Bold' if bold else 'Slide-Regular')
        paragraph = Paragraph(value, style)
        _, h = paragraph.wrap(w, 1000)
        if top + h > height - 26:
            raise ValueError('Slide text exceeds the bottom margin')
        paragraph.drawOn(c, x, height - top - h)
        return h

    def begin(title, page):
        c.setFillColor(white)
        c.rect(0, 0, width, height, fill=1, stroke=0)
        c.setFillColor(HexColor(blue))
        c.rect(0, height - 112.5, width, 112.5, fill=1, stroke=0)
        size = 35
        while pdfmetrics.stringWidth(title, 'Slide-Bold', size) > width - 105:
            size -= 1
        c.setFont('Slide-Bold', size)
        c.setFillColor(white)
        c.drawString(52.5, height - 72, title)
        c.setFont('Slide-Regular', 12)
        c.setFillColor(HexColor('#9aa4b7'))
        c.drawRightString(width - 27, 19, str(page))

    def metric(x, top, w, h, value, label, accent=blue):
        c.setFillColor(HexColor('#f3f5fb'))
        c.roundRect(x, height - top - h, w, h, 12, fill=1, stroke=0)
        c.setStrokeColor(HexColor(accent))
        c.setLineWidth(3)
        c.line(x + 12, height - top, x + w - 12, height - top)
        text(value, x + 18, top + 15, w - 36, size=32, color=accent, bold=True)
        text(label, x + 18, top + 65, w - 36, size=18, color=muted)

    def card(x, top, w, h, title, description):
        c.setFillColor(HexColor('#f3f5fb'))
        c.roundRect(x, height - top - h, w, h, 14, fill=1, stroke=0)
        text(title, x + 24, top + 20, w - 48, size=25, color=blue, bold=True)
        text(description, x + 24, top + 69, w - 48, size=20)

    begin('Benchmark: hiểu tiếng Việt đời thường', 9)
    metric(872, 158, 276, 117, '120 câu', '90 cơ bản / 30 tổ hợp')
    metric(872, 302, 276, 117, '7 kiểu viết', 'Cùng đáp án chuẩn')
    metric(872, 446, 276, 117, '840 đầu vào', 'Cho mỗi phương pháp')
    text('Chấm hành động và kết quả thực thi: đúng kỳ, chỉ tiêu, điều kiện, tập dòng và thứ tự.',
         52.5, 601, width - 105, size=19, color=muted)
    c.showPage()

    rule = [r['rule_accuracy_percent'] for r in rows]
    gem = [r['gemini_accuracy_percent'] for r in rows]
    delta = [b - a for a, b in zip(rule, gem)]
    span = lambda values: f'{min(values):.1f}–{max(values):.1f}%'.replace('.', ',')
    begin('Benchmark: so sánh bộ luật và Gemini', 10)
    metric(872, 158, 276, 117, span(rule), 'Bộ luật · 7 kiểu')
    metric(872, 302, 276, 117, span(gem), 'Gemini · llm_full', '#8c52ff')
    metric(872, 446, 276, 117, f'+{min(delta):.1f}–{max(delta):.1f}'.replace('.', ','),
           'Điểm phần trăm theo kiểu', '#3898c9')
    text('Gemini đạt tỷ lệ đúng cao hơn bộ luật ở cả bảy kiểu diễn đạt trong bảng kết quả này.',
         52.5, 601, width - 105, size=19, color=muted)
    c.showPage()

    begin('Đánh giá có thể kiểm chứng', 11)
    card(52.5, 153, 522, 181, 'Cùng đầu vào và cách chấm',
         'Bộ luật và Gemini dùng cùng câu hỏi, gold, snapshot và các biến thể giữ nghĩa.')
    card(622.5, 153, 525, 181, 'Đúng cả hành động và kết quả',
         'Đối chiếu kỳ, chỉ tiêu, điều kiện, tập doanh nghiệp và thứ tự; giữ dung sai số học.')
    card(52.5, 361, 522, 181, 'Mã chạy trong sandbox',
         'AST allow-list, worker riêng, giới hạn thời gian; mã sinh bị chặn đọc/ghi file và mạng.')
    card(622.5, 361, 525, 181, 'Lưu lại để đối chiếu',
         'Lưu mã, kết quả dự đoán và lý do đúng/sai. Kết quả từ máy khác có nguồn riêng.')
    text('Phạm vi: bộ phát triển/hiệu chỉnh đã biết. Cần bộ câu hỏi độc lập để đánh giá tổng quát.',
         52.5, 586, width - 105, size=19, color=muted)
    c.showPage()

    begin('Tái lập benchmark và sản phẩm', 18)
    for x, w, value, label in [(52.5, 250, '120', 'Câu hỏi · 90 cơ bản<br/>30 tổ hợp'),
                                (337.5, 250, '840', 'Đầu vào mỗi phương pháp<br/>7 kiểu diễn đạt'),
                                (622.5, 250, '14', 'Notebook 00–13<br/>Module Python dùng chung'),
                                (907.5, 240, '7', 'Trang web<br/>FastAPI · Render')]:
        metric(x, 160, w, 165, value, label)
    text('QUY TRÌNH TÁI LẬP', 65, 368, width - 130, size=17, color=muted, bold=True)
    text('Snapshot → Câu hỏi + gold → Luật / Gemini → Sandbox → CSV và biểu đồ',
         65, 408, width - 130, size=25, color=blue, bold=True)
    text('Xuất lại biểu đồ từ kết quả đã lưu, không gọi API:', 65, 487, width - 130, size=21)
    text('python scripts/plot_benchmark_comparison.py', 65, 533, width - 130, size=24, color=blue)
    text('Checkpoint cục bộ và kết quả từ máy khác được giữ theo đúng nguồn để kiểm tra lại.',
         65, 592, width - 130, size=19, color=muted)
    c.showPage()
    c.save()
    return buffer.getvalue()


def add_demo_link(document):
    """Add a demo button and a separate website link/QR to the closing slide."""
    import pymupdf
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.colors import HexColor, white
    from reportlab.graphics.shapes import Drawing
    from reportlab.graphics.barcode.qr import QrCodeWidget
    from reportlab.graphics import renderPDF

    qr = QrCodeWidget(WEB_URL)
    bounds = qr.getBounds()
    scale = 160 / (bounds[2] - bounds[0])
    drawing = Drawing(160, 160, transform=[scale, 0, 0, scale, 0, 0])
    drawing.add(qr)
    renderPDF.drawToFile(drawing, str(SLIDES / 'resources/web_qr.pdf'))
    page = document[-1]
    links = page.get_links()
    targets = {link.get('uri') for link in links}
    if {DEMO_URL, WEB_URL}.issubset(targets) and 'Website của nhóm' in page.get_text():
        return
    if targets.intersection({DEMO_URL, WEB_URL}):
        for link in links:
            if link.get('uri') in (DEMO_URL, WEB_URL):
                page.delete_link(link)
        # Remove an earlier closing-slide card, keeping the full-page backdrop
        # and the thank-you heading outside this rectangle.
        page.add_redact_annot(pymupdf.Rect(60, 435, 1140, 645), fill=(37 / 255, 52 / 255, 111 / 255))
        page.apply_redactions(images=0, graphics=1)
    fonts = Path('C:/Windows/Fonts')
    pdfmetrics.registerFont(TTFont('Demo-Regular', str(fonts / 'segoeui.ttf')))
    pdfmetrics.registerFont(TTFont('Demo-Bold', str(fonts / 'seguisb.ttf')))
    width, height = page.rect.width, page.rect.height
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=(width, height))
    c.setFillColor(HexColor('#f3f5fb'))
    c.roundRect(65, height - 635, 430, 190, 18, fill=1, stroke=0)
    c.roundRect(525, height - 635, 610, 190, 18, fill=1, stroke=0)
    c.setFillColor(HexColor('#25346f'))
    c.setFont('Demo-Bold', 26)
    c.drawString(90, height - 486, 'Demo của nhóm')
    c.drawString(550, height - 486, 'Website của nhóm')
    c.setFillColor(HexColor('#69738b'))
    c.setFont('Demo-Regular', 15.5)
    c.drawString(90, height - 519, 'Video demo trên Google Drive')
    c.setFont('Demo-Regular', 13.5)
    c.drawString(550, height - 519, WEB_URL)
    c.setFillColor(HexColor('#25346f'))
    c.roundRect(90, height - 590, 380, 45, 10, fill=1, stroke=0)
    c.roundRect(550, height - 590, 350, 45, 10, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont('Demo-Bold', 17)
    c.drawCentredString(280, height - 574, 'Xem demo trên Google Drive')
    c.drawCentredString(725, height - 574, 'Mở website')
    renderPDF.draw(drawing, c, 950, height - 620)
    c.save()
    overlay = pymupdf.open(stream=buffer.getvalue(), filetype='pdf')
    page.show_pdf_page(page.rect, overlay, 0)
    page.insert_link({'kind': pymupdf.LINK_URI, 'from': pymupdf.Rect(65, 445, 495, 635), 'uri': DEMO_URL})
    page.insert_link({'kind': pymupdf.LINK_URI, 'from': pymupdf.Rect(525, 445, 1135, 635), 'uri': WEB_URL})
    overlay.close()


def build(source, output, rows):
    import pymupdf

    BUILD.mkdir(parents=True, exist_ok=True)
    backup = BUILD / 'source_original.pdf'
    if not backup.is_file():
        shutil.copyfile(source, backup)
    original = pymupdf.open(backup)
    if len(original) != 20:
        raise ValueError('Expected the existing 20-page presentation')
    width, height = original[0].rect.width, original[0].rect.height
    if abs(width - 1200) > 1 or abs(height - 675) > 1:
        raise ValueError('Unexpected slide dimensions')
    replacement = pymupdf.open(stream=replacement_pages(width, height, rows), filetype='pdf')
    mapping = {n - 1: i for i, n in enumerate(REPLACED)}
    result = pymupdf.open()
    for i in range(len(original)):
        doc, number = (replacement, mapping[i]) if i in mapping else (original, i)
        result.insert_pdf(doc, from_page=number, to_page=number)
    for page, name in [(9, 'benchmark_rule'), (10, 'benchmark_comparison')]:
        chart = pymupdf.open(SLIDES / 'resources' / f'{name}.pdf')
        result[page - 1].show_pdf_page(pymupdf.Rect(60, 141, 843, 582), chart, 0, keep_proportion=True)
        chart.close()
    add_demo_link(result)
    result.set_metadata({**original.metadata, 'title': 'AI Financial Data Assistant — Benchmark',
                         'subject': 'Benchmark: 120 questions, 7 input styles; saved results',
                         'creator': 'scripts/update_benchmark_slides.py'})
    output.parent.mkdir(parents=True, exist_ok=True)
    result.save(output, garbage=4, deflate=True)
    result.close()
    replacement.close()
    updated = pymupdf.open(output)
    targets = {link.get('uri') for link in updated[-1].get_links()}
    if not {DEMO_URL, WEB_URL}.issubset(targets):
        raise ValueError('The final slide is missing a demo or website link')
    page_text = updated[9].get_text()
    for row in rows:
        for key in ('rule_accuracy_percent', 'gemini_accuracy_percent'):
            if percent(row[key]) not in page_text:
                raise ValueError('Missing comparison value in rendered PDF: ' + percent(row[key]))
    if any(term in ''.join(updated[n - 1].get_text() for n in REPLACED)
           for term in ('100%', '96,6%', '283', '474', 'CHƯA CHỐT', 'BẢN XEM TRƯỚC')):
        raise ValueError('Obsolete benchmark claims remain on updated slides')
    same_pages = []
    for i in range(20):
        if i + 1 in UPDATED:
            updated[i].get_pixmap(matrix=pymupdf.Matrix(.9, .9)).save(BUILD / f'page_{i + 1:02}.png')
        else:
            before = original[i].get_pixmap(matrix=pymupdf.Matrix(.25, .25)).samples
            after = updated[i].get_pixmap(matrix=pymupdf.Matrix(.25, .25)).samples
            if before != after:
                raise ValueError(f'Unrelated page changed: {i + 1}')
            same_pages.append(i + 1)
    if len(updated) != 20:
        raise ValueError('Slide count changed')
    updated.close()
    original.close()
    return backup, same_pages


def package_sources():
    """Bundle only editable slide sources, required graphics, fonts and notes."""
    tex_files = [SLIDES / 'main.tex', SLIDES / 'metadata.tex', *sorted((SLIDES / 'slides').glob('*.tex'))]
    frame_count = sum(p.read_text(encoding='utf-8').count(r'\begin{frame}') for p in tex_files)
    if frame_count != 20:
        raise ValueError(f'Expected 20 Beamer frames, got {frame_count}')
    files = set(tex_files)
    files.update(SLIDES / name for name in ('main.bib', 'README.md', 'speaker_notes.md', 'evidence.md'))
    files.update(p for p in (SLIDES / 'fonts').iterdir() if p.is_file())
    for p in tex_files:
        for name in re.findall(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}', p.read_text(encoding='utf-8')):
            graphic = SLIDES / name
            if not graphic.is_file():
                raise FileNotFoundError('Missing slide graphic: ' + name)
            files.add(graphic)
    target = SLIDES / 'ai_financial_assistant_overleaf.zip'
    temporary = target.with_suffix('.zip.tmp')
    with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(files):
            archive.write(path, path.relative_to(SLIDES).as_posix())
    with zipfile.ZipFile(temporary) as archive:
        if archive.testzip() is not None:
            raise ValueError('Source ZIP failed integrity verification')
    temporary.replace(target)
    return target, len(files)


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, help='Input PDF; defaults to the current slide.pdf or an existing slides (1).pdf.')
    ap.add_argument('--output', type=Path, default=SLIDES / 'slide.pdf')
    ap.add_argument('--sync-existing', action='store_true', help='Update both existing slides (1).pdf copies after validation.')
    args = ap.parse_args()
    source = args.source or next((p for p in (SLIDES / 'slide.pdf', ROOT / 'slides (1).pdf', SLIDES / 'slides (1).pdf') if p.is_file()), None)
    if source is None:
        ap.error('No slide PDF found; provide --source.')
    _, rows = load_results()
    charts(rows)
    backup, same_pages = build(source, args.output, rows)
    synchronized = []
    if args.sync_existing:
        for target in (ROOT / 'slides (1).pdf', SLIDES / 'slides (1).pdf'):
            if target.resolve() != args.output.resolve():
                shutil.copyfile(args.output, target)
                synchronized.append(target.relative_to(ROOT).as_posix())
    source_zip, source_files = package_sources()
    validation = {
        'updated_at': datetime.now(timezone.utc).isoformat(), 'pdf_pages': 20,
        'pdf_path': args.output.relative_to(ROOT).as_posix(), 'pdf_sha256': digest(args.output),
        'source_backup': backup.relative_to(ROOT).as_posix(), 'source_sha256': digest(backup),
        'updated_slides': list(UPDATED), 'unchanged_pages_visual_match': same_pages,
        'demo_slide': 20, 'demo_url': DEMO_URL,
        'web_url': WEB_URL, 'qr_url': WEB_URL, 'demo_qr': False,
        'benchmark_source': 'reports/benchmark/gemini_llm_full/comparison.summary.json',
        'benchmark_source_sha256': digest(ROOT / 'reports/benchmark/gemini_llm_full/comparison.summary.json'),
        'model_calls': 0, 'benchmark_rerun': False, 'comparison_styles': 7,
        'external_score_source': 'user_reported_other_machine', 'synchronized_pdfs': synchronized,
        'latex_compiled_locally': False,
        'source_zip': source_zip.relative_to(ROOT).as_posix(),
        'source_zip_sha256': digest(source_zip), 'source_files': source_files,
    }
    (SLIDES / 'benchmark_validation.json').write_text(json.dumps(validation, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    prior_validation = SLIDES / 'validation.json'
    if prior_validation.is_file() and not (BUILD / 'previous_validation.json').is_file():
        shutil.copyfile(prior_validation, BUILD / 'previous_validation.json')
    prior_validation.write_text(json.dumps(validation, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(validation, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
