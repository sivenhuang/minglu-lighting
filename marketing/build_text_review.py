# -*- coding: utf-8 -*-
"""生成产品文本信息审查表（太阳能 / 非太阳能 两个 sheet）。

字段来源为产品页 HTML 与 data.js。每字段成对输出「当前值_字段」+ 空白「更正_字段」黄色列。
规格参数不在本表范围（已有专门的规格审查表）。

用法：python marketing/build_text_review.py
"""
import re, os, glob, html, json
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'output', '产品文本信息审查表-2026-12-09.xlsx')

FIELDS = [
    ('页面标题', 'Title / OG / Twitter'),
    ('H1 标题', 'H1'),
    ('详情标题', 'Detail Title'),
    ('描述', 'Meta / OG / Twitter Description'),
    ('产品描述', 'data.js Description'),
    ('概述段落', 'Overview'),
    ('卖点', 'Features'),
    ('应用场景', 'Applications'),
    ('选择理由', 'Why Choose Minglu'),
    ('FAQ 问答', 'FAQ Q&A'),
    ('About 小标题', 'About Heading'),
    ('FAQ 小标题', 'FAQ Heading'),
    ('图片 Alt', 'Image Alts'),
]


def clean(x):
    x = re.sub(r'<[^>]+>', ' ', x)
    return html.unescape(re.sub(r'\s+', ' ', x)).strip()


def get(pat, h, flags=0):
    m = re.search(pat, h, flags)
    return clean(m.group(1)) if m else ''


def list_after(h, heading, tag='ul'):
    m = re.search(re.escape(heading) + r'</h3>\s*<' + tag + r'[^>]*>(.*?)</' + tag + r'>', h, re.S)
    if not m:
        return []
    return [clean(v) for v in re.findall(r'<li[^>]*>(.*?)</li>', m.group(1), re.S)]


def extract(pid, h, desc_map):
    d = {}
    d['页面标题'] = get(r'<title>(.*?)</title>', h)
    d['H1 标题'] = get(r'<h1[^>]*>(.*?)</h1>', h, re.S)
    d['详情标题'] = get(r'<h2 class="product-title-detail">(.*?)</h2>', h, re.S)
    d['描述'] = get(r'<meta name="description" content="([^"]*)"', h)
    d['产品描述'] = desc_map.get(pid, '')
    d['概述段落'] = get(r'<p class="overview-intro">(.*?)</p>', h, re.S)
    feats = []
    m = re.search(r'<h3 class="detail-section-title">Features</h3>\s*<ul[^>]*>(.*?)</ul>', h, re.S)
    if m:
        feats = [clean(v) for v in re.findall(r'<li[^>]*>(.*?)</li>', m.group(1), re.S)]
    d['卖点'] = '\n'.join(feats)
    d['应用场景'] = '\n'.join(list_after(h, 'Typical Applications'))
    d['选择理由'] = '\n'.join(list_after(h, 'Why Choose Minglu Lighting'))
    qs = [clean(v) for v in re.findall(r'<summary[^>]*>(.*?)</summary>', h, re.S)]
    ans = [clean(v) for v in re.findall(r'<div class="pfq-answer">(.*?)</div>', h, re.S)]
    d['FAQ 问答'] = '\n'.join('Q%d: %s\nA%d: %s' % (i + 1, q, i + 1, ans[i] if i < len(ans) else '')
                            for i, q in enumerate(qs))
    d['About 小标题'] = get(r'<h2 class="section-title">About the (.*?)</h2>', h, re.S)
    m = re.search(r'<h2 class="section-title pfq-title">(.*?)</h2>', h, re.S)
    d['FAQ 小标题'] = clean(m.group(1)) if m else ''
    alts = [html.unescape(a) for a in re.findall(r'<img[^>]+alt="([^"]*)"', h)]
    seen = []
    for a in alts:
        if a and a not in seen:
            seen.append(a)
    d['图片 Alt'] = '\n'.join(seen)
    return d


def main():
    s = open(os.path.join(ROOT, 'assets/js/products-data.js'), encoding='utf-8').read()
    desc_map = dict(re.findall(r'\{id:"([^"]+)".*?description:"((?:[^"\\]|\\.)*)"', s))
    desc_map = {k: html.unescape(v) for k, v in desc_map.items()}
    idcat = dict(re.findall(r'\{id:"([^"]+)".*?categorySlug:"([^"]+)"', s))
    idname = dict(re.findall(r'\{id:"([^"]+)",name:"([^"]*)"', s))

    solar, nonsolar = [], []
    for f in glob.glob(os.path.join(ROOT, 'product', '*.html')):
        pid = os.path.basename(f)[:-5]
        h = open(f, encoding='utf-8', errors='ignore').read()
        row = {'id': pid, 'name': idname.get(pid, ''), 'cat': idcat.get(pid, ''), 'v': extract(pid, h, desc_map)}
        (solar if idcat.get(pid, '').startswith('solar') else nonsolar).append(row)
    solar.sort(key=lambda x: x['id'])
    nonsolar.sort(key=lambda x: x['id'])

    wb = openpyxl.Workbook()
    ws0 = wb.active
    ws0.title = '说明'
    notes = [
        ['产品文本信息审查表', ''],
        ['生成日期', '2026-12-09'],
        ['基准', '当前线上源文件最新状态（含 p26 MTR、p139 ML6T、规格表全部更正）'],
        ['范围', '全部 96 款产品。太阳能 72 款、非太阳能 24 款，分两个 sheet。'],
        ['字段', '页面标题 / H1 / 详情标题 / 描述 / 产品描述 / 概述 / 卖点 / 应用场景 / 选择理由 / FAQ / About 小标题 / FAQ 小标题 / 图片 Alt，共 13 项。'],
        ['填写方式', '在黄色「更正_字段」列填写新文本。留空表示保留当前值。多项内容用换行分隔，保持与当前值一致的格式。'],
        ['不含项', '技术规格参数不在此表。规格已由「太阳能产品规格审查表-2026-12-09.xlsx」与「产品规格全量审查表-2026-12-08.xlsx」覆盖。'],
        ['同步说明', '页面标题同时出现在 title / og:title / twitter:title；描述同时出现在 meta / og:description / twitter:description。填写一次将同步三处。'],
        ['FAQ 格式', 'Q 为问题、A 为答案，按序号配对。FAQ 同时写入 HTML 与 JSON-LD，填写后两处同步。'],
        ['实体字符', '当前值已把 &amp; 等 HTML 实体解码为可见字符（如 &）。写回时会自动转义。'],
        ['图片 Alt', '按该页图片 alt 去重后列出。主图、缩略图、详情图共用同一产品名时只显示一次。'],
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

    for title, rows in [('太阳能产品文本', solar), ('非太阳能产品文本', nonsolar)]:
        ws = wb.create_sheet(title)
        head = ['序号', '产品ID', '产品名', '分类']
        for disp, _en in FIELDS:
            head += ['当前值_' + disp, '更正_' + disp]
        head += ['页面链接']
        ws.append(head)
        for i, row in enumerate(rows, 1):
            base = [i, row['id'], row['name'], row['cat']]
            for disp, _en in FIELDS:
                base += [row['v'][disp], None]
            base += ['https://minglulighting.com/product/%s.html' % row['id']]
            ws.append(base)
        ws.freeze_panes = 'E2'
        ws.column_dimensions['A'].width = 6
        ws.column_dimensions['B'].width = 10
        ws.column_dimensions['C'].width = 34
        ws.column_dimensions['D'].width = 22
        for j, c in enumerate(ws[1], 1):
            c.fill = hdr_fill
            c.font = Font(bold=True, color='FFFFFF', size=10)
            c.alignment = Alignment(wrap_text=True, vertical='center')
            c.border = border
        for j in range(5, 5 + len(FIELDS) * 2):
            col = ws.cell(2, j).column_letter
            ws.column_dimensions[col].width = 42
        for r in range(2, ws.max_row + 1):
            for j in range(5, 5 + len(FIELDS) * 2):
                cell = ws.cell(r, j)
                cell.alignment = Alignment(wrap_text=True, vertical='top')
                cell.border = border
                cell.fill = cur_fill if (j - 5) % 2 == 0 else fix_fill

    wb.save(OUT)
    print('已生成:', OUT)
    print('太阳能:', len(solar), '非太阳能:', len(nonsolar), '字段:', len(FIELDS))


if __name__ == '__main__':
    main()
