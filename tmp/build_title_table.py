# -*- coding: utf-8 -*-
"""生成「产品标题 + 悬浮文案」对照表（xlsx）"""
import json, re, glob, os, math
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

d = json.load(open('tmp/products_dump.json', encoding='utf-8'))
products, cats = d['products'], d['cats']

# --- 抓分类页卡片上的悬浮文案 ---
overlay = {}     # id -> text
onpage = set()   # 出现在分类页卡片网格里的产品
for f in glob.glob('category/*.html'):
    c = open(f, encoding='utf-8').read()
    for m in re.finditer(r'<div class="product-card">(?:(?!<div class="product-card">).)*?</div>\s*</div>', c, re.S):
        blk = m.group(0)
        pid = re.search(r'\.\./product/([A-Za-z0-9\-]+)\.html', blk)
        if not pid:
            continue
        pid = pid.group(1)
        onpage.add(pid)
        ov = re.search(r'<div class="product-card-overlay"><p>(.*?)</p></div>', blk, re.S)
        if ov:
            overlay[pid] = re.sub(r'\s+', ' ', ov.group(1)).strip()

rows = []
for i, p in enumerate(products, 1):
    ov = overlay.get(p['id'])
    if p['id'] not in onpage:
        status = '分类页未展示'
    elif ov is None:
        status = '分类页无悬浮文案'
    elif ov == p['desc']:
        status = '一致'
    else:
        status = '不同'
    rows.append([i, p['id'], p['cat'], p['name'], p['desc'], ov or '', status])

# --- 写 xlsx ---
wb = Workbook()
ws = wb.active
ws.title = '产品标题与悬浮文案'

HDR = ['序号', '产品ID', '分类', '标题（卡片/列表显示）', '悬浮文案（列表页）', '分类页卡片悬浮文案', '状态']
WIDTH = [6, 10, 22, 46, 62, 62, 14]

dark = 'FF0A1628'
teal = 'FF0D9488'
amber = 'FFFFF4E5'
grey = 'FFF3F4F6'

ws.append(HDR)
for i, w in enumerate(WIDTH, 1):
    ws.column_dimensions[get_column_letter(i)].width = w

for c in ws[1]:
    c.font = Font(bold=True, color='FFFFFFFF', size=11)
    c.fill = PatternFill('solid', fgColor=dark)
    c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
ws.row_dimensions[1].height = 34

thin = Side(style='thin', color='FFE5E7EB')
border = Border(left=thin, right=thin, top=thin, bottom=thin)

for r in rows:
    ws.append(r)
    row = ws.max_row
    lines = max(math.ceil(len(str(r[3])) / 44), math.ceil(len(str(r[4])) / 60),
                math.ceil(len(str(r[5])) / 60), 1)
    ws.row_dimensions[row].height = min(15 * lines + 4, 120)
    for ci in range(1, len(HDR) + 1):
        cell = ws.cell(row=row, column=ci)
        cell.border = border
        cell.alignment = Alignment(vertical='top', wrap_text=True,
                                   horizontal='center' if ci in (1, 2, 7) else 'left')
        cell.font = Font(size=10, bold=(ci == 4))
    st = ws.cell(row=row, column=7)
    if r[6] == '一致':
        st.font = Font(size=10, color='FF0F766E', bold=True)
    elif r[6] == '不同':
        st.font = Font(size=10, color='FFB45309', bold=True)
        st.fill = PatternFill('solid', fgColor=amber)
        ws.cell(row=row, column=6).fill = PatternFill('solid', fgColor=amber)
    else:
        st.font = Font(size=10, color='FF6B7280')
        st.fill = PatternFill('solid', fgColor=grey)
    if r[0] % 2 == 0:
        for ci in (1, 2, 3, 4, 5):
            ws.cell(row=row, column=ci).fill = PatternFill('solid', fgColor='FFF9FAFB')

ws.freeze_panes = 'A2'
ws.auto_filter.ref = 'A1:G%d' % ws.max_row

# --- 汇总页 ---
ws2 = wb.create_sheet('分类汇总')
ws2.append(['分类', '产品数', '分类页展示数', '悬浮文案与列表页一致', '不一致', '未展示'])
for i, w in enumerate([24, 10, 14, 20, 10, 10], 1):
    ws2.column_dimensions[get_column_letter(i)].width = w
for c in ws2[1]:
    c.font = Font(bold=True, color='FFFFFFFF')
    c.fill = PatternFill('solid', fgColor=dark)
    c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

for cat in cats:
    mine = [r for r in rows if r[2] == cat['name']]
    n = len(mine)
    show = sum(1 for r in mine if r[6] in ('一致', '不同', '分类页无悬浮文案'))
    same = sum(1 for r in mine if r[6] == '一致')
    diff = sum(1 for r in mine if r[6] == '不同')
    none = sum(1 for r in mine if r[6] == '分类页未展示')
    ws2.append([cat['name'], n, show, same, diff, none])
tt = ['合计', len(rows),
      sum(1 for r in rows if r[6] in ('一致', '不同', '分类页无悬浮文案')),
      sum(1 for r in rows if r[6] == '一致'),
      sum(1 for r in rows if r[6] == '不同'),
      sum(1 for r in rows if r[6] == '分类页未展示')]
ws2.append(tt)
for row in ws2.iter_rows(min_row=2, max_row=ws2.max_row, max_col=6):
    for cell in row:
        cell.border = border
        cell.alignment = Alignment(horizontal='center' if cell.column > 1 else 'left', vertical='center')
        cell.font = Font(size=10, bold=(cell.row == ws2.max_row))
ws2.freeze_panes = 'A2'

out = 'output/产品标题与悬浮文案对照表-2026-12-03.xlsx'
wb.save(out)
print('saved', out, 'rows', len(rows))
print('status counts:', {k: sum(1 for r in rows if r[6] == k) for k in ['一致', '不同', '分类页无悬浮文案', '分类页未展示']})
