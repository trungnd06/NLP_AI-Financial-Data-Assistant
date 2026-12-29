"""Prepare a reviewable single-benchmark/slide preview; never delete, commit or push incomplete results.

Default writes only git-ignored reports/build/benchmark_refresh_preview/.
--check-ready reports whether all 840 Gemini predictions have completed.
"""

import argparse
from collections import Counter
import hashlib
from io import BytesIO
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]


def checksum(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ready_for_release(rule,gem):
    styles={'original','no_diacritics','lowercase','typo','filler','teencode','chat_style'}
    blocks=gem.get('results',[])
    return bool(gem.get('completed') and gem.get('status')=='completed' and gem.get('completed_runs')==840 and
                gem.get('planned_runs')==840 and len(blocks)==7 and
                {b.get('perturbation') for b in blocks}==styles and
                all(b.get('complete') and b.get('completed')==120 and b.get('accuracy') is not None for b in blocks) and
                all(isinstance(rule.get(key),str) and len(rule[key])==64 and rule[key]==gem.get(key)
                    for key in ('questions_sha256','ground_truth_sha256','variants_sha256')) and
                bool(rule.get('snapshot')) and rule.get('snapshot')==gem.get('snapshot'))


def main():
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check-ready',action='store_true')
    args=ap.parse_args()
    rule_dir=ROOT/'reports/benchmark'
    gem_dir=rule_dir/'gemini_llm_full'
    rule=json.loads((rule_dir/'summary.json').read_text(encoding='utf-8'))
    gem=json.loads((gem_dir/'summary.json').read_text(encoding='utf-8'))
    ready=ready_for_release(rule,gem)
    status={'ready_for_final_cleanup':ready,'gemini_completed':gem['completed_runs'],'gemini_planned':gem['planned_runs'],
            'blocker':None if ready else gem.get('error') or 'Gemini evaluation is incomplete'}
    if args.check_ready:
        print(json.dumps(status,ensure_ascii=False));return 0 if ready else 2
    target=(ROOT/'reports/build/benchmark_refresh_preview').resolve()
    if not target.is_relative_to(ROOT.resolve()):raise ValueError('Preview path is outside workspace')
    target.mkdir(parents=True,exist_ok=True)
    canonical=target/'evaluation/questions/benchmark'
    canonical.mkdir(parents=True,exist_ok=True)
    source=ROOT/'evaluation/questions/benchmark'
    for name in ('questions.jsonl','ground_truth.jsonl'):
        shutil.copyfile(source/name,canonical/name)
    shutil.copyfile(source/'robustness.jsonl',canonical/'variants.jsonl')
    shutil.copyfile(ROOT/'evaluation/questions/nlp_bench_v2/examples.jsonl',canonical/'examples.jsonl')
    manifest={'benchmark_version':'benchmark','questions':120,'by_level':{'core':90,'compositional':30},
              'evaluation_styles':7,'evaluation_runs_per_method':840,'purpose':'development/calibration; previously evaluated questions, not independent held-out',
              'files':{n:checksum(canonical/n) for n in ('questions.jsonl','ground_truth.jsonl','variants.jsonl','examples.jsonl')},
              'preview_only':True,'ready_for_final_cleanup':ready}
    (canonical/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    # Inventory is a plan only: no deletion is performed by this preparation script.
    directories=[]
    scan=[]
    tokens=('benchmark',)
    for name in ('README.md','pipeline.md','Makefile'):
        text=(ROOT/name).read_text(encoding='utf-8')
        found=[t for t in tokens if t in text]
        if found:scan.append({'file':name,'references':found})
    for folder in ('configs','src','scripts','tests','notebooks','docs','app','reports/paper','reports/slides_ipbeja'):
        for p in (ROOT/folder).rglob('*'):
            if p.suffix not in ('.py','.md','.yaml','.yml','.tex','.ipynb','.js','.html'):continue
            text=p.read_text(encoding='utf-8',errors='replace')
            found=[t for t in tokens if t in text]
            if found:scan.append({'file':p.relative_to(ROOT).as_posix(),'references':found})
    plan={'status':status,'canonical_question_folder':'evaluation/questions/benchmark',
          'canonical_report_folder':'reports/benchmark','single_slide_pdf':'reports/slides_ipbeja/slide.pdf',
          'delete_after_complete':directories,
          'also_replace':[],
          'preserve':['all data snapshots and secrets outside Git','risk datasets/models/results','conversation/export features',
                      'truthful calibration provenance','Gemini checkpoint until all rows are safely migrated'],
          'references_to_update':scan,
          'commits':[{'message':'Unify NLP benchmark','scope':'self-contained questions, gold, examples, config, runners and tests'},
                     {'message':'Refresh results and slides','scope':'complete measured results, current-only charts, web evaluation and slide PDF'},
                     {'message':'Update evaluation docs','scope':'README, pipeline, notebook workflow, report/slide sources and packaging'}],
          'git_author':{'name':'trungnd06','email':'nguyenductrung1355@gmail.com'},
          'remote':'https://github.com/trungnd06/NLP_AI-Financial-Data-Assistant.git',
          'execution_guard':'Do not remove source suites or commit/push until Gemini is completed and post-migration tests pass.'}
    (target/'release_plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    figures=target/'figures';figures.mkdir(exist_ok=True)
    chart_rule(rule,figures)
    finished=[b for b in gem['results'] if b['complete']]
    chart_comparison(rule,finished,gem,figures)
    pdf_source=next((p for p in (ROOT/'reports/slides_ipbeja/slide.pdf',ROOT/'slides (1).pdf',ROOT/'reports/slides_ipbeja/slides (1).pdf') if p.is_file()),None)
    if pdf_source is None:raise FileNotFoundError('No current slide PDF found')
    render_deck(pdf_source,target/'slide.preview.pdf',figures,rule,gem,ready)
    (target/'README.md').write_text(
        '# Bản xem trước: chỉ trình bày benchmark hiện hành\n\n'
        f"Gemini: {gem['completed_runs']}/{gem['planned_runs']} lượt. Bản này chưa được commit hoặc push; không xóa dữ liệu benchmark nguồn.\n\n"
        'PDF thay trang 9–11 và 18 bằng số liệu hiện hành, mọi trang có nhãn bản xem trước. Bản PDF gốc được giữ nguyên.\n\n'
        'release_plan.json liệt kê phạm vi hợp nhất, các nơi cần sửa tham chiếu và 3 commit dự kiến.\n\n'
        'Điểm benchmark là hiệu chỉnh/phát triển từ câu đã biết, không phải test độc lập.\n',encoding='utf-8')
    print(json.dumps({**status,'preview_pdf':str(target/'slide.preview.pdf'),'release_plan':str(target/'release_plan.json'),
                      'references_to_migrate':len(scan),'deleted_paths':0,'committed':False,'pushed':False},ensure_ascii=False))
    return 0


def setup_matplotlib():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    font=Path('C:/Windows/Fonts/arial.ttf')
    if font.is_file():
        font_manager.fontManager.addfont(str(font));plt.rcParams['font.family']=font_manager.FontProperties(fname=str(font)).get_name()
    return plt


def chart_rule(rule,folder):
    plt=setup_matplotlib();rows=rule['results']
    fig,ax=plt.subplots(figsize=(9,4.8))
    bars=ax.barh([r['label'] for r in rows],[r['accuracy']*100 for r in rows],color='#3b98c9',height=.62)
    ax.invert_yaxis();ax.set_xlim(0,100);ax.set_title('Bộ luật · 120 mục mỗi kiểu',fontsize=15,pad=14)
    ax.set_xlabel('Tỷ lệ đúng (%)');ax.grid(axis='x',alpha=.15);ax.set_axisbelow(True)
    for side in ('top','right','left'):ax.spines[side].set_visible(False)
    for b,r in zip(bars,rows):ax.text(b.get_width()+1,b.get_y()+b.get_height()/2,f"{r['accuracy']*100:.1f}%".replace('.',','),va='center')
    fig.tight_layout()
    for suffix in ('png','pdf'):fig.savefig(folder/f'nlp_rule_accuracy.{suffix}',dpi=180,bbox_inches='tight')
    plt.close(fig)


def chart_comparison(rule,finished,gem,folder):
    plt=setup_matplotlib();import numpy as np
    prior={r['perturbation']:r for r in rule['results']};y=np.arange(len(finished));w=.32
    fig,ax=plt.subplots(figsize=(9,4.6))
    a=ax.barh(y-w/2,[prior[r['perturbation']]['accuracy']*100 for r in finished],height=w,label='Bộ luật',color='#3b98c9')
    b=ax.barh(y+w/2,[r['accuracy']*100 for r in finished],height=w,label='Gemini · llm_full',color='#8750ef')
    ax.set_yticks(y,[r['label'] for r in finished]);ax.invert_yaxis();ax.set_xlim(0,110)
    ax.set_title('Các nhóm đã đo đủ 120 mục',fontsize=15,pad=35)
    ax.legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=2,frameon=False)
    ax.grid(axis='x',alpha=.15);ax.set_axisbelow(True);ax.set_xlabel('Tỷ lệ đúng (%)')
    for side in ('top','right','left'):ax.spines[side].set_visible(False)
    for bar in list(a)+list(b):ax.text(bar.get_width()+1,bar.get_y()+bar.get_height()/2,f'{bar.get_width():.1f}%'.replace('.',','),va='center')
    fig.tight_layout()
    for suffix in ('png','pdf'):fig.savefig(folder/f'nlp_comparison.{suffix}',dpi=180,bbox_inches='tight')
    plt.close(fig)


def render_deck(source,destination,figures,rule,gem,ready):
    import pymupdf
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.colors import HexColor,white
    from reportlab.platypus import Paragraph
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.utils import ImageReader
    fontdir=Path('C:/Windows/Fonts')
    regular,bold=fontdir/'arial.ttf',fontdir/'arialbd.ttf'
    if not regular.is_file() or not bold.is_file():
        import matplotlib
        fontdir=Path(matplotlib.get_data_path())/'fonts/ttf'
        regular,bold=fontdir/'DejaVuSans.ttf',fontdir/'DejaVuSans-Bold.ttf'
    pdfmetrics.registerFont(TTFont('FA-Regular',str(regular)))
    pdfmetrics.registerFont(TTFont('FA-Bold',str(bold)))
    pdfmetrics.registerFontFamily('FA-Regular',normal='FA-Regular',bold='FA-Bold',italic='FA-Regular',boldItalic='FA-Bold')
    source_doc=pymupdf.open(source);W,H=source_doc[0].rect.width,source_doc[0].rect.height
    buffer=BytesIO();c=canvas.Canvas(buffer,pagesize=(W,H))
    blue=HexColor('#25346f');ink=HexColor('#24314e');muted=HexColor('#69738b')
    style=ParagraphStyle('body',fontName='FA-Regular',fontSize=18,leading=27,textColor=ink)
    small=ParagraphStyle('small',parent=style,fontSize=15,leading=22,textColor=muted)
    def text(t,x,y,width,small_font=False):
        p=Paragraph(t,small if small_font else style);_,h=p.wrap(width,1000);p.drawOn(c,x,H-y-h);return h
    def begin(title,page):
        c.setFillColor(white);c.rect(0,0,W,H,fill=1,stroke=0)
        c.setFillColor(blue);c.rect(0,H-112.5,W,112.5,fill=1,stroke=0)
        c.setFillColor(white);c.setFont('FA-Bold',31);c.drawString(52.5,H-72,title)
        c.setFont('FA-Regular',12);c.setFillColor(muted);c.drawRightString(W-27,19,str(page))
    def card(x,y,w,h,title,body):
        c.setFillColor(HexColor('#f4f6fc'));c.roundRect(x,H-y-h,w,h,14,fill=1,stroke=0)
        c.setFillColor(blue);c.setFont('FA-Bold',24);c.drawString(x+22,H-y-39,title)
        text(body,x+22,y+56,w-44)
    # Slide 9: only the current benchmark's measured rule chart.
    begin('Hiểu tiếng Việt đời thường',9)
    c.drawImage(ImageReader(str(figures/'nlp_rule_accuracy.png')),35,118,width=800,height=410,preserveAspectRatio=True,anchor='c',mask='auto')
    card(865,160,285,153,'120 mục','90 mục cơ bản<br/>30 mục tổ hợp')
    card(865,335,285,160,'7 kiểu viết','840 lượt mỗi phương pháp<br/>Cùng đáp án và cách chấm')
    text('Bộ luật đạt 79,2–80,8% trên các kiểu biến đổi. Đây là bộ hiệu chỉnh từ câu đã biết; điểm cao hơn do phân bố độ khó, không phải mô hình đã được cải thiện.',52,565,W-105,True)
    c.showPage()
    # Slide 10: never present missing styles as measured results.
    begin('So sánh bộ luật và Gemini',10)
    c.drawImage(ImageReader(str(figures/'nlp_comparison.png')),35,124,width=800,height=407,preserveAspectRatio=True,anchor='c',mask='auto')
    card(865,160,285,153,'Cùng đầu vào','Cùng dữ liệu, gold<br/>Cùng 120 mục mỗi kiểu')
    card(865,335,285,160,'Tiến độ Gemini',f"{gem['completed_runs']}/{gem['planned_runs']} lượt<br/>"+('Đã hoàn thành' if ready else 'Chưa hoàn thành: hết quota'))
    text('Gemini dùng nhánh llm_full tự sinh truy vấn, khác luồng web ưu tiên luật. Chỉ hiển thị điểm của nhóm đã chạy đủ 120 mục; chưa chốt điểm toàn bộ khi còn thiếu.',52,565,W-105,True)
    c.showPage()
    # Slide 11 replaces obsolete latency/token/100%-benchmark claims.
    begin('Đánh giá có thể kiểm chứng',11)
    card(52,160,525,165,'Đúng cả hành động và kết quả','So đúng kỳ, chỉ tiêu, điều kiện, tập doanh nghiệp và thứ tự xếp hạng; không chỉ so văn bản câu trả lời.')
    card(622,160,525,165,'Thực thi được kiểm soát','Kiểm tra AST, worker riêng, giới hạn thời gian; mã sinh không được đọc/ghi file hoặc gọi mạng.')
    card(52,350,525,165,'Khóa đầu vào trước khi chạy','Cùng snapshot và checksum; giữ nguyên đáp án. Lưu mã dự đoán, kết quả và lý do đúng/sai theo từng mục.')
    card(622,350,525,165,'Nêu rõ giới hạn','Bộ hiệu chỉnh/phát triển đã biết, không phải test độc lập. Lỗi API dừng và lưu tiến độ, không tính câu chưa chạy là sai.')
    text('Giữ lời giải thích, mã Pandas và nguồn số liệu để người dùng tự kiểm tra. Benchmark chỉ đo phần truy vấn một lượt, không thay thế kiểm thử hội thoại và an toàn.',52,565,W-105,True)
    c.showPage()
    # Slide 18 removes old test totals and screenshots containing obsolete benchmark charts.
    begin('Tái lập một benchmark hiện hành',18)
    card(52,160,250,155,'120 mục','90 cơ bản / 30 tổ hợp<br/>Bộ hiệu chỉnh đã biết')
    card(337,160,250,155,'840 lượt','7 kiểu biến đổi<br/>cho mỗi phương pháp')
    card(622,160,250,155,'14 notebook','00–13<br/>Module dùng chung')
    card(907,160,240,155,'7 trang web','FastAPI + giao diện<br/>Triển khai Render')
    text('<b>Quy trình:</b> bộ câu hỏi + gold → bộ luật / Gemini → sandbox → kết quả từng mục → bảng và biểu đồ → slide.',65,370,W-130)
    text('<b>Khôi phục được:</b> checkpoint theo từng câu; cùng model, đầu vào, snapshot và cách chấm khi tiếp tục. Chạy lại không mất các kết quả đã hoàn thành.',65,447,W-130)
    text('Bản xem trước hiện chờ hoàn thành Gemini; các phiên bản benchmark nguồn vẫn được giữ để không làm hỏng khả năng tiếp tục.',65,562,W-130,True)
    c.showPage();c.save()
    replacements=pymupdf.open(stream=buffer.getvalue(),filetype='pdf')
    mapping={8:0,9:1,10:2,17:3};out=pymupdf.open()
    watermark=BytesIO();wc=canvas.Canvas(watermark,pagesize=(W,H))
    wc.setFont('FA-Bold',9);wc.setFillColor(HexColor('#b45309'))
    wc.drawCentredString(W/2,6,f"BẢN XEM TRƯỚC — Gemini {gem['completed_runs']}/{gem['planned_runs']} lượt — CHƯA CHỐT ĐỂ PUSH")
    wc.save();wm=pymupdf.open(stream=watermark.getvalue(),filetype='pdf')
    for i in range(len(source_doc)):
        if i in mapping:out.insert_pdf(replacements,from_page=mapping[i],to_page=mapping[i])
        else:out.insert_pdf(source_doc,from_page=i,to_page=i)
        out[-1].show_pdf_page(out[-1].rect,wm,0,overlay=True)
    destination.parent.mkdir(parents=True,exist_ok=True)
    out.save(destination,garbage=4,deflate=True)
    assert len(out)==20


if __name__=='__main__':raise SystemExit(main())
