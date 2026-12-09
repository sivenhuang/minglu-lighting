# -*- coding: utf-8 -*-
"""生成三张截图圈中文本的审查表。

圈中字段：
  图1 分类页卡片：卡片标题、卡片描述(overlay)
  图2 产品页 Hero：H1 标题、Hero 副标题、详情标题
  图3 Overview：About 小标题、概述段落

用法：python marketing/build_circled_text_review.py
"""
import re, os, glob, html
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'output', '产品圈中文本审查表-2026-12-09.xlsx')

FIELDS = [
    '卡片标题',
    '卡片描述',
    'Hero 标题',
    'Hero 副标题',
    '详情标题',
    'About 小标题',
    '概述段落',
]


def clean(x):
    x = re.sub(r'<[^>]+>', ' ', x)
    return html.unescape(re.sub(r'\s+', ' ', x)).strip()


def get(pat, h, flags=0):
    m = re.search(pat, h, flags)
    return clean(m.group(1)) if m else ''


def find_card(pid):
    """在产品页与分类页中定位该产品的卡片块。"""
    for f in glob.glob(os.path.join(ROOT, 'category', '*.html')) + glob.glob(os.path.join(ROOT, '*.html')):
        s = open(f, encoding='utf-8', errors='ignore').read()
        for pat in [r'\.\./product/' + re.escape(pid) + r'\.html', r'product/' + re.escape(pid) + r'\.html']:
            for m in re.finditer(pat, s):
                # 向前找卡片起点
                start = s.rfind('<div class="product-card">', 0, m.start())
                if start < 0:
                    continue
                end = s.find('<div class="product-card">', m.start())
                block = s[start:end if end > 0 else m.start() + 4000]
                return block, os.path.basename(f)
    return '', ''


def extract(pid):
    h = open(os.path.join(ROOT, 'product', pid + '.html'), encoding='utf-8', errors='ignore').read()
    block, cardpage = find_card(pid)
    d = {}
    d['卡片标题'] = get(r'class="product-card-title"[^>]*>(.*?)</a>', block, re.S)
    d['卡片描述'] = get(r'class="product-card-overlay"><p>(.*?)</p>', block, re.S)
    d['Hero 标题'] = get(r'<section class="page-hero">.*?<h1[^>]*>(.*?)</h1>', h, re.S)
    d['Hero 副标题'] = get(r'<section class="page-hero">.*?</h1>\s*<p>(.*?)</p>', h, re.S)
    d['详情标题'] = get(r'<h2 class="product-title-detail">(.*?)</h2>', h, re.S)
    d['About 小标题'] = get(r'<h2 class="section-title">About the (.*?)</h2>', h, re.S)
    d['概述段落'] = get(r'<p class="overview-intro">(.*?)</p>', h, re.S)
    return d, cardpage


def main():
    s = open(os.path.join(ROOT, 'assets/js/products-data.js'), encoding='utf-8').read()
    idcat = dict(re.findall(r'\{id:"([^"]+)".*?categorySlug:"([^"]+)"', s))
    idname = dict(re.findall(r'\{id:"([^"]+)",name:"([^"]*)"', s))

    solar, nonsolar = [], []
    for f in glob.glob(os.path.join(ROOT, 'product', '*.html')):
        pid = os.path.basename(f)[:-5]
        d, cardpage = extract(pid)
        row = {'id': pid, 'name': idname.get(pid, ''), 'cat': idcat.get(pid, ''),
               'cardpage': cardpage, 'v': d}
        (solar if idcat.get(pid, '').startswith('solar') else nonsolar).append(row)
    solar.sort(key=lambda x: x['id'])
    nonsolar.sort(key=lambda x: x['id'])

    wb = openpyxl.Workbook()
    ws0 = wb.active
    ws0.title = '说明'
    notes = [
        ['产品圈中文本审查表', ''],
        ['生成日期', '2026-12-09'],
        ['基准', '当前线上源文件最新状态'],
        ['范围', '全部 96 款产品。太阳能 72 款、非太阳能 24 款，分两个 sheet。'],
        ['图1 卡片', '卡片标题（分类页 product-card-title）、卡片描述（product-card-overlay，即鼠标悬停显示的文案）。'],
        ['图2 Hero', 'Hero 标题（page-hero h1）、Hero 副标题（page-hero 内 h1 下的 p）、详情标题（product-title-detail）。'],
        ['图3 Overview', 'About 小标题（About the ...）、概述段落（overview-intro）。'],
        ['字段数', '7 项。每项含当前值 + 空白「更正_字段」黄色列。'],
        ['填写方式', '在黄色列填写新文本。留空表示保留当前值。'],
        ['同步提醒', '卡片标题与 Hero 标题、详情标题常为同一产品名，改其一处时请考虑三处一致性。卡片描述与 data.js description 同源，写回时同步。'],
        ['实体字符', '当前值已把 &amp; 等 HTML 实体解码为可见字符，写回时自动转义。'],
    ]
    for r in notes:
        ws0.append(r)
    ws0.column_dimensions['A'].width = 18
    ws0.column_dimensions['B'].width = 110
    ws0['A1'].font = Font(bold=True, size=14, color='FFFFFF')
    ws0['A1'].fill = PatternFill('solid', fgColor='0D9488')
    for row in ws0.iter_rows(min_row=2):
        row[0].font = Font(bold=True)
        row[1].alignment = Alignment(wrap_text=True, vertical='top')

    hdr_fill = PatternFill('solid', fgColor='1E293B')
    cur_fill = PatternFill('solid', fgColor='E0F2FE')
    fix_fill = PatternFill('solid', fgColor='FEF3C7')
    thin = Side(style='thin', color='CBD5E1')
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for title, rows in [('太阳能产品圈中文本', solar), ('非太阳能产品圈中文本', nonsolar)]:
        ws = wb.create_sheet(title)
        head = ['序号', '产品ID', '产品名', '分类', '卡片所在页']
        for f in FIELDS:
            head += ['当前值_' + f, '更正_' + f]
        head += ['页面链接']
        ws.append(head)
        for i, row in enumerate(rows, 1):
            base = [i, row['id'], row['name'], row['cat'], row['cardpage']]
            for f in FIELDS:
                base += [row['v'][f], None]
            base += ['https://minglulighting.com/product/%s.html' % row['id']]
            ws.append(base)
        ws.freeze_panes = 'F2'
        for col, w in [('A', 6), ('B', 10), ('C', 34), ('D', 22), ('E', 26)]:
            ws.column_dimensions[col].width = w
        for j, c in enumerate(ws[1], 1):
            c.fill = hdr_fill
            c.font = Font(bold=True, color='FFFFFF', size=10)
            c.alignment = Alignment(wrap_text=True, vertical='center')
            c.border = border
        for j in range(6, 6 + len(FIELDS) * 2):
            ws.column_dimensions[ws.cell(2, j).column_letter].width = 50
        for r in range(2, ws.max_row + 1):
            for j in range(6, 6 + len(FIELDS) * 2):
                cell = ws.cell(r, j)
                cell.alignment = Alignment(wrap_text=True, vertical='top')
                cell.border = border
                cell.fill = cur_fill if (j - 6) % 2 == 0 else fix_fill

    wb.save(OUT)
    print('已生成:', OUT)
    print('太阳能:', len(solar), '非太阳能:', len(nonsolar), '字段:', len(FIELDS))


if __name__ == '__main__':
    main()
