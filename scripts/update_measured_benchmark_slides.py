"""Update the four NLP evidence pages of the current 32-page PDF from measured results.

No API calls, benchmark reruns or training. Unrelated pages are verified visually.
The source is backed up by SHA-256 before replacing the PDF.
"""

import argparse
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
SLIDES = ROOT / 'reports/slides_ipbeja'
DEFAULT_PDF = SLIDES / 'AI_Financial_Assistant_LaTeX_INTER_v3_with_experiments.pdf'
UPDATED_PDF = SLIDES / 'AI_Financial_Assistant_LaTeX_INTER_v3_benchmark_updated.pdf'
BUILD = ROOT / 'reports/build/measured_benchmark_update'
PAGES = (14, 16, 17, 18)
BLUE, PINK, NAVY, MUTED = '#389bd2', '#de348e', '#253573', '#64748b'
STYLES = ('original', 'no_diacritics', 'lowercase', 'typo', 'filler', 'teencode', 'chat_style')
LABELS = ('Câu gốc', 'Không dấu', 'Chữ thường', 'Lỗi gõ', 'Từ đệm', 'Viết tắt', 'Kiểu chat')
FAMILIES = {
    'annual_multi_trend': 'Xu hướng nhiều chỉ tiêu / năm',
    'filtered_rank': 'Xếp hạng có điều kiện loại trừ',
    'inclusive_unit': 'Biên bao hàm và đổi đơn vị',
    'industry_statistic': 'Thống kê theo ngành',
    'metric_comparison': 'So sánh giữa các chỉ tiêu',
    'multi_metric': 'Truy xuất đồng thời nhiều chỉ tiêu',
    'negated_union': 'Phủ định trên hợp điều kiện',
    'nested_logic': 'Logic AND / OR lồng nhau',
    'previous_quarter': 'Suy ra quý liền trước',
    'streak_exclusion': 'Chuỗi liên tiếp và loại trừ',
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def pct(value):
    return f'{value:.1f}%'.replace('.', ',')


def load_results():
    base = ROOT / 'reports/benchmark'
    rule, gem = read(base/'summary.json'), read(base/'gemini_llm_full/summary.json')
    comparison = read(base/'gemini_llm_full/comparison.summary.json')
    checkpoint = base/'gemini_llm_full/checkpoint.jsonl'
    audit = read(base/'gemini_llm_full/completion_audit.json')
    if not (gem['completed'] and gem['completed_runs'] == gem['planned_runs'] == rule['runs'] == 840):
        raise ValueError('Expected a completed matching 840-input run')
    for key in ('questions_sha256', 'ground_truth_sha256', 'variants_sha256', 'snapshot'):
        if rule[key] != gem[key]: raise ValueError('Benchmark contracts differ: '+key)
    if digest(checkpoint) != audit['checkpoint_sha256']:
        raise ValueError('Checkpoint differs from the completed audit')
    rows = [json.loads(line) for line in checkpoint.read_text(encoding='utf-8').splitlines() if line.strip()]
    if len(rows) != 840 or len({(r['question_id'], r['perturbation']) for r in rows}) != 840:
        raise ValueError('Missing or duplicate predictions')
    gm = {r['perturbation']: r for r in gem['results']}
    cm = {r['perturbation']: r for r in comparison['results']}
    if set(gm) != set(STYLES) or set(cm) != set(STYLES): raise ValueError('Expected seven styles')
    for style in STYLES:
        block, plot = gm[style], cm[style]
        group = [r for r in rows if r['perturbation'] == style]
        if not (block['complete'] and len(group) == block['questions'] == 120 and
                sum(r['correct'] for r in group) == block['correct'] and
                abs(plot['gemini_accuracy_percent']-block['accuracy']*100) < 1e-9 and
                plot['gemini_source'] == 'local_checkpoint'):
            raise ValueError('Measured result mismatch: '+style)
    return rule, gem, rows


def make_figures(rule, gem, rows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    import numpy as np

    font = Path('C:/Windows/Fonts/segoeui.ttf')
    font_manager.fontManager.addfont(str(font))
    plt.rcParams.update({'font.family': font_manager.FontProperties(fname=str(font)).get_name(),
                         'font.size': 11, 'pdf.fonttype': 42})
    rm = {r['perturbation']: r for r in rule['results']}
    gm = {r['perturbation']: r for r in gem['results']}
    rv = [rm[k]['accuracy']*100 for k in STYLES]
    gv = [gm[k]['accuracy']*100 for k in STYLES]
    output = BUILD/'figures'; output.mkdir(parents=True, exist_ok=True)

    def polish(ax):
        ax.grid(axis='y', alpha=.16); ax.set_axisbelow(True)
        for side in ('top','right','left'): ax.spines[side].set_visible(False)
        ax.tick_params(length=0, colors=NAVY)
        ax.spines['bottom'].set_color('#cbd5e1')

    def save(fig, name):
        fig.savefig(output/f'{name}.pdf', bbox_inches='tight', facecolor='white')
        fig.savefig(output/f'{name}.png', dpi=160, bbox_inches='tight', facecolor='white')
        plt.close(fig)

    y = np.arange(7)
    fig, ax = plt.subplots(figsize=(8.8, 4.2))
    a = ax.bar(y-.19, rv, .36, color=BLUE, label='Bộ luật')
    b = ax.bar(y+.19, gv, .36, color=PINK, label='Gemini · llm_full')
    for bars in (a,b): ax.bar_label(bars, labels=[pct(r.get_height()).replace('%','') for r in bars], padding=3, fontsize=9)
    ax.set_xticks(y, LABELS, rotation=18, ha='right'); ax.set_ylim(0,112)
    ax.set_ylabel('Tỷ lệ đúng (%)'); ax.legend(loc='lower center', bbox_to_anchor=(.5,1.0), ncol=2, frameon=False)
    polish(ax); fig.tight_layout(); save(fig,'overview')

    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    a = ax.barh(y-.18, rv, .32, color=BLUE, label='Bộ luật')
    b = ax.barh(y+.18, gv, .32, color=PINK, label='Gemini · llm_full')
    for bars in (a,b): ax.bar_label(bars, labels=[pct(r.get_width()) for r in bars], padding=4, fontsize=10)
    ax.set_yticks(y,LABELS); ax.invert_yaxis(); ax.set_xlim(0,108); ax.set_xticks([0,25,50,75,100])
    ax.set_xlabel('Tỷ lệ đúng (%)'); ax.legend(loc='lower center', bbox_to_anchor=(.5,1.01), ncol=2, frameon=False)
    polish(ax); ax.grid(False,axis='y'); ax.grid(axis='x',alpha=.16)
    fig.tight_layout(); save(fig,'robustness')

    delta = [b-a for a,b in zip(rv,gv)]
    fig, ax = plt.subplots(figsize=(3.6,4.6))
    ax.hlines(y,0,delta,color='#e6d7ed',linewidth=2)
    ax.scatter(delta,y,color=PINK,s=40)
    for i,value in enumerate(delta): ax.text(value+.4,i,'+'+pct(value).replace('%',''),va='center',fontsize=10,color=PINK)
    ax.set_yticks(y,LABELS); ax.invert_yaxis(); ax.set_xlim(0,20); ax.set_xticks([0,5,10,15,20])
    ax.set_xlabel('Điểm phần trăm'); polish(ax); ax.grid(False,axis='y');ax.grid(axis='x',alpha=.16)
    fig.tight_layout(); save(fig,'delta')

    fig, axes = plt.subplots(1,2,figsize=(12.6,4.5),sharey=True)
    for ax,level,title in zip(axes,('core','compositional'),('90 mục cơ bản / kiểu','30 mục tổ hợp / kiểu')):
        rvalues=[rm[k]['by_level'][level]['correct']/rm[k]['by_level'][level]['questions']*100 for k in STYLES]
        gvalues=[gm[k]['by_level'][level]['correct']/gm[k]['by_level'][level]['questions']*100 for k in STYLES]
        for shift,values,color,label in ((-.2,rvalues,BLUE,'Bộ luật'),(.2,gvalues,PINK,'Gemini')):
            bars=ax.bar(y+shift,values,.37,color=color,label=label)
            ax.bar_label(bars,labels=[pct(v).replace('%','') for v in values],fontsize=8,padding=3,rotation=90)
        ax.set_xticks(y,['Gốc','Không\ndấu','Chữ\nthường','Lỗi\ngõ','Từ\nđệm','Viết\ntắt','Kiểu\nchat'])
        ax.set_ylim(0,116);ax.set_title(title,color=NAVY,pad=15);polish(ax)
    axes[0].set_ylabel('Tỷ lệ đúng (%)');axes[0].legend(loc='lower center',bbox_to_anchor=(1.1,1.14),ncol=2,frameon=False)
    fig.tight_layout(); save(fig,'complexity')

    family_blocks=[]
    fig,ax=plt.subplots(figsize=(10.3,4.9))
    for i,(family,label) in enumerate(FAMILIES.items()):
        block=sorted((r for r in rows if r['family']=='compositional/'+family),
                     key=lambda r:(STYLES.index(r['perturbation']),r['question_id']))
        if len(block)!=21: raise ValueError('Expected 3 items x 7 styles: '+family)
        correct=sum(r['correct'] for r in block)
        for j,r in enumerate(block):
            ax.scatter(j,i,s=32,facecolors=PINK if r['correct'] else 'white',
                       edgecolors=PINK if r['correct'] else '#94a3b8',linewidths=.8)
        ax.text(21.0,i,f'{correct}/21',va='center',fontweight='bold',color=NAVY,fontsize=11)
        family_blocks.append({'family':family,'label':label,'correct':correct,'runs':len(block)})
    ax.set_yticks(range(10),FAMILIES.values());ax.invert_yaxis();ax.set_xlim(-.5,23)
    ax.tick_params(length=0,labelsize=11,colors=NAVY)
    ax.set_xticks([])
    for spine in ax.spines.values(): spine.set_visible(False)
    ax.set_xlabel('Mỗi chấm: 1 đầu vào · 3 mục × 7 kiểu viết / họ',labelpad=17,color=MUTED)
    fig.tight_layout(); save(fig,'families')
    return output,family_blocks,rv,gv,delta


def overlay(width,height,rule,gem,figures,families,rv,gv,delta):
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
    from reportlab.lib.colors import HexColor
    from reportlab.platypus import Paragraph
    from reportlab.lib.styles import ParagraphStyle
    fonts=Path('C:/Windows/Fonts')
    pdfmetrics.registerFont(TTFont('Measured-Regular',str(fonts/'segoeui.ttf')))
    pdfmetrics.registerFont(TTFont('Measured-Bold',str(fonts/'seguisb.ttf')))
    pdfmetrics.registerFontFamily('Measured-Regular',normal='Measured-Regular',bold='Measured-Bold')
    buffer=BytesIO(); c=canvas.Canvas(buffer,pagesize=(width,height))
    def text(value,x,top,w,size=15,color=NAVY,bold=False):
        style=ParagraphStyle('measured',fontName='Measured-Bold' if bold else 'Measured-Regular',
                             fontSize=size,leading=size*1.35,textColor=HexColor(color))
        p=Paragraph(value,style);_,h=p.wrap(w,400)
        if top+h>501: raise ValueError('Text exceeds benchmark content area')
        p.drawOn(c,x,height-top-h)
    def metric(x,value,label,color):
        c.setFillColor(HexColor('#f3f6fb'));c.roundRect(x,height-190,275,72,10,fill=1,stroke=0)
        text(value,x+15,126,245,size=27,color=color,bold=True)
        text(label,x+15,164,245,size=11,color=MUTED)
    rc=sum(b['correct'] for b in rule['results'])
    gc=sum(b['correct'] for b in gem['results'])
    metric(40,pct(rc/840*100),f'Bộ luật · {rc}/840 đầu vào đúng',BLUE)
    metric(340,pct(gc/840*100),f'Gemini llm_full · {gc}/840 đầu vào đúng',PINK)
    metric(640,'840 / 840','Đã hoàn tất · đủ bảy kiểu diễn đạt',NAVY)
    text('120 mục × 7 kiểu viết',680,230,230,size=21,color=PINK,bold=True)
    text('90 mục cơ bản và 30 mục tổ hợp; cùng câu hỏi, gold và snapshot cho hai phương pháp.',680,278,230,size=15)
    text('Đối chiếu hành động, chỉ tiêu, điều kiện, tập dòng và thứ tự kết quả.',680,368,230,size=15,color=MUTED)
    text('Các biến thể là cách viết của cùng mục; 840 đầu vào không phải 840 câu hỏi độc lập.',40,480,875,size=12,bold=True)
    c.showPage()
    text(f'Gemini: {pct(min(gv))}–{pct(max(gv))}; tăng {pct(min(delta)).replace("%","")}–{pct(max(delta)).replace("%","")} điểm phần trăm so với luật.',40,451,875,size=16,color=PINK,bold=True)
    text('Đủ 120 đầu vào mỗi kiểu; toàn bộ điểm lấy từ dự đoán đã lưu và được chấm lại.',40,482,875,size=12,bold=True)
    c.showPage()
    text('Cùng bảy kiểu diễn đạt; tỷ lệ đúng được tính riêng trong từng nhóm độ khó.',40,451,875,size=16,bold=True)
    text('Bộ phát triển/hiệu chỉnh đã biết; không suy kết quả này thành độ chính xác trên câu hỏi độc lập.',40,484,875,size=12,color=MUTED)
    c.showPage()
    perfect=sum(b['correct']==b['runs'] for b in families)
    text(f'{perfect} / 10',730,158,190,size=37,color=PINK,bold=True)
    text('họ đạt 21/21 đầu vào đúng trên đủ bảy kiểu viết.',730,226,185,size=18,bold=True)
    text('210 lượt tổ hợp: 10 họ × 3 mục × 7 kiểu.',730,316,185,size=16,color=MUTED)
    text('Chấm đúng cả hành động và kết quả thực thi.',730,396,185,size=16,color=MUTED)
    text('Màu hồng: đúng · chấm trống: sai. Không chọn lại câu hỏi hoặc bỏ kết quả sai.',40,480,875,size=12,bold=True)
    c.showPage();c.save()
    return buffer.getvalue()


def update(source,output):
    import pymupdf
    rule,gem,rows=load_results()
    BUILD.mkdir(parents=True,exist_ok=True)
    source_hash=digest(source)
    backup=BUILD/f'source_{source_hash[:16]}.pdf'
    if not backup.is_file(): shutil.copy2(source,backup)
    if digest(backup)!=source_hash: raise ValueError('Source backup checksum differs')
    original=pymupdf.open(backup)
    if len(original)!=32 or any(tuple(p.rect)!=(0,0,960,540) for p in original):
        raise ValueError('Expected the latest 32-page 960x540 presentation')
    expected={14:'07 /',16:'07 /',17:'07 /',18:'07 /'}
    for number,marker in expected.items():
        if marker not in original[number-1].get_text():raise ValueError('Unexpected page order')
    figures,families,rv,gv,delta=make_figures(rule,gem,rows)
    replacements=pymupdf.open(stream=overlay(960,540,rule,gem,figures,families,rv,gv,delta),filetype='pdf')
    result=pymupdf.open(backup)
    placements={14:[('overview',(37,207,656,455))],
                16:[('robustness',(33,116,625,443)),('delta',(634,148,927,422))],
                17:[('complexity',(35,117,925,441))],
                18:[('families',(36,137,701,453))]}
    for index,number in enumerate(PAGES):
        page=result[number-1]
        page.add_redact_annot(pymupdf.Rect(28,105,934,503),fill=(1,1,1))
        page.apply_redactions(images=1,graphics=1,text=0)
        page.show_pdf_page(page.rect,replacements,index)
        for name,rect in placements[number]:
            chart=pymupdf.open(figures/f'{name}.pdf')
            page.show_pdf_page(pymupdf.Rect(rect),chart,0)
            chart.close()
    output.parent.mkdir(parents=True,exist_ok=True)
    temp=output.with_suffix('.updating.pdf')
    result.save(temp,garbage=4,deflate=True);result.close();replacements.close()
    changed=pymupdf.open(temp)
    unchanged=[]
    for i in range(len(original)):
        if i+1 in PAGES:
            changed[i].get_pixmap(matrix=pymupdf.Matrix(1.2,1.2)).save(BUILD/f'after_page_{i+1}.png')
        else:
            before=original[i].get_pixmap(matrix=pymupdf.Matrix(.5,.5)).samples
            after=changed[i].get_pixmap(matrix=pymupdf.Matrix(.5,.5)).samples
            if before!=after:raise ValueError(f'Unrelated page changed: {i+1}')
            unchanged.append(i+1)
        if [(l.get('uri'),l.get('page'),tuple(l['from'])) for l in original[i].get_links()] != [(l.get('uri'),l.get('page'),tuple(l['from'])) for l in changed[i].get_links()]:
            raise ValueError(f'Link changed: {i+1}')
    rendered=changed[15].get_text()
    for value in gv:
        if pct(value) not in rendered:raise ValueError('Missing percentage in updated PDF: '+pct(value))
    changed.close();original.close();temp.replace(output)
    evidence={
        'updated_at':datetime.now(timezone.utc).isoformat(),'pdf_pages':32,
        'pdf_path':output.relative_to(ROOT).as_posix(),'pdf_sha256':digest(output),
        'source_backup':backup.relative_to(ROOT).as_posix(),'source_sha256':source_hash,
        'updated_slides':list(PAGES),'unchanged_pages_visual_match':unchanged,
        'all_links_preserved':True,'comparison_source':'local_checkpoint',
        'gemini_completed':840,'gemini_correct':sum(b['correct'] for b in gem['results']),
        'rule_correct':sum(b['correct'] for b in rule['results']),
        'per_style':[{'style':k,'rule_percent':r,'gemini_percent':g} for k,r,g in zip(STYLES,rv,gv)],
        'compositional_families':families,'family_runs':21,'perfect_families':sum(b['correct']==21 for b in families),
        'checkpoint_sha256':digest(ROOT/'reports/benchmark/gemini_llm_full/checkpoint.jsonl'),
        'benchmark_source_sha256':digest(ROOT/'reports/benchmark/gemini_llm_full/summary.json'),
        'model_calls':0,'benchmark_rerun':False,
    }
    for name in ('measured_benchmark_validation.json','benchmark_validation.json'):
        (SLIDES/name).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:evidence[k] for k in ('pdf_path','pdf_pages','updated_slides','unchanged_pages_visual_match','gemini_completed','gemini_correct','perfect_families')},ensure_ascii=False))
    return evidence


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source',type=Path,default=DEFAULT_PDF)
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    update(args.source,args.output or UPDATED_PDF)


if __name__=='__main__': main()
