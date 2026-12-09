"""基于统一后的 24 款非太阳能产品页 + data.js，生成规格审查表。
字段严格按 p110 的 4 大项 18 字段，每字段成对输出「当前值」+ 空白「更正_」列。
占位补值单独标出，供用户审查更正。

用法：python marketing/build_nonsolar_spec_review.py
"""
import os, re, html, glob, collections, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# 与 unify_nonsolar_specs.py 的 TEMPLATE 严格一致（p110 模板）
TEMPLATE = [
    ('General', ['Model', 'Power', 'Material', 'Certifications', 'Warranty',
                 'Waterproof', 'Working Temperature']),
    ('Electrical', ['Input Voltage', 'Power Factor', 'Driver', 'Dimming']),
    ('LED Light', ['LED Chip', 'Efficacy', 'Color Temperature', 'Beam Angle']),
    ('Dimensions', ['Product Size', 'Packaging Size', 'Net / Gross Weight']),
]

# 本轮统一时补入的占位值（原站无真实数据，需重点审查）
# 注意：Aluminum Alloy / IP65 / -20°C~60°C 等是原规格表已有值，不算占位
PLACEHOLDER_VALUES = {'Model-specific', 'Customizable', '180LM/W'}

GROUP_PAT = re.compile(r'<tr class="spec-group"><td colspan="2">([^<]+)</td></tr>')
ROW_PAT = re.compile(r'<tr><td>([^<]+)</td><td>([^<]*)</td></tr>')


def page_specs(pid):
    s = open('product/%s.html' % pid, encoding='utf-8', errors='ignore').read()
    cur, out = '', collections.defaultdict(list)
    for line in s.splitlines():
        gm = GROUP_PAT.search(line)
        if gm:
            cur = html.unescape(gm.group(1)).strip()
            continue
        for k, v in ROW_PAT.findall(line):
            out[(cur, html.unescape(k).strip())].append(html.unescape(v).strip())
    return out, set(html.unescape(g).strip() for g in GROUP_PAT.findall(s))


D = open('assets/js/products-data.js', encoding='utf-8').read()
meta = {}
for m in re.finditer(r'\{id:"([^"]+)",name:"([^"]*)"', D):
    pid = m.group(1)
    end = D.find('{id:"', m.start() + 5)
    seg = D[m.start(): end if end > 0 else len(D)]
    cm = re.search(r'category:"([^"]+)"', seg)
    meta[pid] = {'name': m.group(2), 'category': cm.group(1) if cm else ''}

pids, spec = [], {}
for f in sorted(glob.glob('product/*.html')):
    pid = os.path.basename(f)[:-5]
    sp, grps = page_specs(pid)
    # 非太阳能：无 Solar Panel 组，有 Electrical 组
    if 'Solar Panel' not in grps and 'Electrical' in grps:
        pids.append(pid)
        spec[pid] = sp

FIELDS = []
for gname, fields in TEMPLATE:
    grp = {'General': '基础', 'Electrical': '电气',
           'LED Light': 'LED', 'Dimensions': '尺寸'}[gname]
    for f in fields:
        FIELDS.append(('%s / %s' % (gname, f), gname, f, grp))

GROUP_FILL = {'基础': 'D9E2F3', '电气': 'FFF2CC',
              'LED': 'E2EFDA', '尺寸': 'E4DFEC'}
GROUP_FILL_C = {'基础': '8EA9DB', '电气': 'FFD966',
                'LED': 'A9D18E', '尺寸': 'B4A7D6'}

wb = Workbook()
ws0 = wb.active
ws0.title = '说明'
notes = [
    ['非太阳能产品规格审查表', ''],
    ['生成日期', datetime.date.today().isoformat()],
    ['范围', '24 款非太阳能产品（LED路灯 8 / 投光灯 12 / 工矿灯 4），按 products-data.js 分类判定'],
    ['基准', '字段与顺序严格对齐 p110（用户要求统一），4 大项 18 字段'],
    ['字段定位', '按 (分组, 字段名) 精确定位，跨组同名字段不会混淆'],
    ['数据来源', '24 个产品页规格表 + assets/js/products-data.js（name/category）'],
    ['填表方式', '规格审查 sheet 中，每个字段成对输出「当前值」和空白「更正_字段」黄色列，直接填黄色列'],
    ['待关注数', '统计每款产品中占位补值或空值的字段数，≥4 标红（Efficacy 与三个尺寸字段为本轮补入）'],
    ['占位补值', '统一规格时按 p110 补入的默认值：Efficacy=180LM/W（24款）、Product Size/Packaging Size/Net-Gross Weight=Model-specific（24款）、Power=Model-specific（原无 Rated Power 的 8 款）。原站无真实数据，建议优先补全'],
    ['功率继承', '原规格表含 Rated Power 的 16 款已将该值迁入 Power 字段，其余 8 款为 Model-specific'],
    ['页面链接', 'https://minglulighting.com/product/<产品ID>.html'],
]
for row in notes:
    ws0.append(row)
ws0['A1'].font = Font(bold=True, size=14)
for r in range(2, ws0.max_row + 1):
    ws0.cell(r, 1).font = Font(bold=True)
    ws0.cell(r, 2).alignment = Alignment(wrap_text=True, vertical='top')
ws0.column_dimensions['A'].width = 16
ws0.column_dimensions['B'].width = 110

ws = wb.create_sheet('规格审查')
head = ['序号', '产品ID', '产品名', '分类', '待关注数', '页面链接']
for disp, _, _, _ in FIELDS:
    head += ['当前值_' + disp, '更正_' + disp]
ws.append(head)

for ci, h in enumerate(head, 1):
    c = ws.cell(1, ci)
    c.font = Font(color='FFFFFF', bold=True)
    c.alignment = Alignment(wrap_text=True, vertical='center')
    c.fill = PatternFill('solid', fgColor='1F4E78' if ci <= 6 else GROUP_FILL_C[FIELDS[(ci - 7) // 2][3]])

YELLOW = PatternFill('solid', fgColor='FFF2CC')
THIN = Border(bottom=Side(style='hair', color='BFBFBF'))
ORANGE = PatternFill('solid', fgColor='FCE4D6')

for i, pid in enumerate(pids, 1):
    vals, watch = [], 0
    for disp, g, f, grp in FIELDS:
        v = spec[pid].get((g, f), [''])[0]
        vals.append(v)
        if v in PLACEHOLDER_VALUES or not v.strip():
            watch += 1
    line = [i, pid, meta.get(pid, {}).get('name', ''),
            meta.get(pid, {}).get('category', ''), watch,
            'https://minglulighting.com/product/%s.html' % pid]
    for v in vals:
        line += [v, '']
    ws.append(line)
    rr = ws.max_row
    for ci, v in enumerate(vals, 7):
        if v in PLACEHOLDER_VALUES:
            ws.cell(rr, ci).fill = ORANGE
        ws.cell(rr, ci + 1).fill = YELLOW
    for ci in range(1, len(head) + 1):
        cc = ws.cell(rr, ci)
        cc.border = THIN
        cc.alignment = Alignment(vertical='top', wrap_text=(ci >= 7))
    if watch >= 4:
        ws.cell(rr, 5).fill = PatternFill('solid', fgColor='FFC7CE')

ws.freeze_panes = 'F2'
ws.auto_filter.ref = ws.dimensions
widths = [6, 10, 38, 22, 10, 46] + [34, 26] * len(FIELDS)
for idx, w in enumerate(widths, 1):
    ws.column_dimensions[ws.cell(1, idx).column_letter].width = w

ws2 = wb.create_sheet('字段覆盖率')
ws2.append(['字段', '分组', '有值产品数', '占位/空产品数', '覆盖率'])
for c in ws2[1]:
    c.fill = PatternFill('solid', fgColor='1F4E78')
    c.font = Font(color='FFFFFF', bold=True)
for disp, g, f, grp in FIELDS:
    have = sum(1 for pid in pids
               if spec[pid].get((g, f), [''])[0]
               and spec[pid][(g, f)][0] not in PLACEHOLDER_VALUES)
    empty = len(pids) - have
    ws2.append([disp, grp, have, empty, '%.0f%%' % (have / len(pids) * 100)])
    ws2.cell(ws2.max_row, 2).fill = PatternFill('solid', fgColor=GROUP_FILL[grp])
for idx, w in enumerate([42, 18, 14, 18, 12], 1):
    ws2.column_dimensions[ws2.cell(1, idx).column_letter].width = w
ws2.freeze_panes = 'A2'
ws2.auto_filter.ref = ws2.dimensions

out = 'output/非太阳能产品规格审查表-2026-12-09.xlsx'
wb.save(out)
print('saved', out)
print('规格审查 sheet:', ws.max_row - 1, 'rows x', ws.max_column, 'cols')
print('字段数:', len(FIELDS), '| 产品数:', len(pids))
