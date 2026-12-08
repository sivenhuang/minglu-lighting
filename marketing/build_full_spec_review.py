"""基于最新产品页 + data.js，生成 96 款产品全量规格审查表。
每字段成对输出：当前值 + 空白「更正_」列，供用户审查后直接填写。
"""
import os, re, html, csv, glob, collections, json, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

ROOT = os.getcwd()
CSV = 'marketing/product-spec-review.csv'
PH = re.compile(r'model-specific|see rated power|^\s*$|^-+\s*$', re.I)

def valid(v):
    v = (v or '').strip()
    return bool(v) and not PH.search(v)

pages = sorted(os.path.basename(f)[:-5] for f in glob.glob('product/*.html'))
group_pat = re.compile(r'<tr class="spec-group"><td colspan="2">([^<]+)</td></tr>')
row_pat = re.compile(r'<tr><td>([^<]+)</td><td>([^<]*)</td></tr>')

def page_specs(pid):
    s = open(f'product/{pid}.html', encoding='utf-8', errors='ignore').read()
    cur = ''; out = collections.defaultdict(list)
    for line in s.splitlines():
        gm = group_pat.search(line)
        if gm:
            cur = html.unescape(gm.group(1)).strip(); continue
        for k, v in row_pat.findall(line):
            out[(cur, html.unescape(k).strip())].append(html.unescape(v).strip())
    return out

spec = {pid: page_specs(pid) for pid in pages}

# data.js 权威 name / category / applications
D = open('assets/js/products-data.js', encoding='utf-8').read()
meta = {}
for m in re.finditer(r'\{id:"([^"]+)",name:"([^"]*)"', D):
    pid = m.group(1)
    end = D.find('{id:"', m.start() + 5)
    seg = D[m.start(): end if end > 0 else len(D)]
    cm = re.search(r'category:"([^"]+)"', seg)
    am = re.search(r'applications:\[([^\]]*)\]', seg)
    apps = ', '.join(x.strip('"') for x in am.group(1).split(',') if x.strip()) if am else ''
    meta[pid] = {'name': m.group(2), 'category': cm.group(1) if cm else '', 'apps': apps}

# CSV 原文，用于标记 Model-specific 占位
by_id = {r['id']: r for r in csv.DictReader(open(CSV, encoding='utf-8-sig'))}

# 字段定义：(显示名, [(group,key)候选], 分组)
F = [
 ('型号 Model',            [('General','Model')], '基础'),
 ('材质 Material',         [('General','Material')], '基础'),
 ('颜色 Color Options',    [('General','Color Options')], '基础'),
 ('认证 Certifications',   [('General','Certifications')], '基础'),
 ('质保 Warranty',         [('General','Warranty')], '基础'),
 ('额定功率 Rated Power',  [('General','Rated Power'),('LED Light','Rated Power')], '基础'),
 ('LED功率 LED Power',     [('General','LED Power')], '基础'),
 ('光通量 Luminous Flux',  [('General','Luminous Flux'),('LED Light','Initial Luminous Flux')], 'LED'),
 ('LED芯片 LED Chip',      [('General','LED Chip'),('LED Light','LED Chip')], 'LED'),
 ('色温 Color Temperature',[('LED Light','Color Temperature')], 'LED'),
 ('光束角 Beam Angle',     [('LED Light','Beam Angle')], 'LED'),
 ('光效 Efficacy',         [('LED Light','Efficacy')], 'LED'),
 ('LED寿命 LED Lifespan',  [('LED Light','Lifespan')], 'LED'),
 ('照明覆盖 Illumination', [('LED Light','Illumination Coverage')], 'LED'),
 ('太阳能板类型 Panel Type',[('Solar Panel','Type')], '太阳能/电池'),
 ('太阳能板功率 Panel Power',[('Solar Panel','Power')], '太阳能/电池'),
 ('太阳能板寿命 Panel Lifespan',[('Solar Panel','Lifespan')], '太阳能/电池'),
 ('电池类型 Battery Type', [('Battery','Type')], '太阳能/电池'),
 ('电池容量 Capacity',     [('Battery','Capacity'),('Battery','Battery')], '太阳能/电池'),
 ('电池寿命 Battery Lifespan',[('Battery','Lifespan')], '太阳能/电池'),
 ('充电时间 Charging',     [('Control & Performance','Charging'),('Battery','Charging')], '太阳能/电池'),
 ('工作时间 Working Time', [('Control & Performance','Working Time'),('Battery','Working Time')], '太阳能/电池'),
 ('备用 Backup/Discharge', [('Control & Performance','Backup / Discharge'),('Battery','Backup')], '太阳能/电池'),
 ('控制系统 Control System',[('Control & Performance','Control System'),('Control & Performance','Control Modes')], '控制/防护'),
 ('工作温度 Working Temp', [('Control & Performance','Working Temperature'),('Performance','Working Temperature')], '控制/防护'),
 ('防护等级 Ingress',      [('Control & Performance','Ingress / Impact Protection'),('Performance','Ingress Protection'),('Control & Performance','Ingress Protection')], '控制/防护'),
 ('灯具尺寸 Lamp Size',    [('Mechanical','Lamp Size'),('Mechanical','Dimensions (Lamp)'),('Mechanical','Lamp Body Size'),('Mechanical','Dimensions')], '机械/电气'),
 ('包装尺寸 Package Size', [('Mechanical','Package Size'),('Mechanical','Carton Size')], '机械/电气'),
 ('重量 Weight',           [('Mechanical','Net / Gross Weight'),('Mechanical','Net Weight')], '机械/电气'),
 ('安装高度 Mounting Height',[('Mechanical','Mounting Height'),('Mechanical','Mounting')], '机械/电气'),
 ('灯杆间距 Pole Spacing', [('Mechanical','Pole Spacing')], '机械/电气'),
 ('灯杆 Mast',             [('Mechanical','Mast')], '机械/电气'),
 ('拖车尺寸 Trailer Size', [('Mechanical','Trailer Size')], '机械/电气'),
 ('部署 Deployment',       [('Mechanical','Deployment')], '机械/电气'),
 ('移动性 Mobility',       [('Mechanical','Mobility')], '机械/电气'),
 ('支架 Bracket',          [('Control & Performance','Bracket')], '机械/电气'),
 ('应用场景 Applications', [('Mechanical','Applications')], '机械/电气'),
 ('输入电压 Input Voltage',[('Electrical','Input Voltage')], '机械/电气'),
 ('功率因数 Power Factor', [('Electrical','Power Factor')], '机械/电气'),
 ('驱动 Driver',           [('Electrical','Driver')], '机械/电气'),
 ('调光 Dimming',          [('Electrical','Dimming')], '机械/电气'),
]

def getval(pid, cands, disp=None):
    if disp == '应用场景 Applications':
        return meta.get(pid, {}).get('apps', '')
    d = spec[pid]
    vals = []
    for key in cands:
        for v in d.get(key, []):
            if v and v not in vals: vals.append(v)
    return ' / '.join(vals[:3])

GROUP_FILL = {
 '基础':'D9E2F3', 'LED':'E2EFDA', '太阳能/电池':'FFF2CC',
 '控制/防护':'FCE4D6', '机械/电气':'E4DFEC',
}
GROUP_FILL_C = {
 '基础':'8EA9DB', 'LED':'A9D18E', '太阳能/电池':'FFD966',
 '控制/防护':'F4B183', '机械/电气':'B4A7D6',
}

wb = Workbook()
ws0 = wb.active; ws0.title = '说明'
notes = [
 ['产品规格全量审查表', ''],
 ['生成日期', datetime.date.today().isoformat()],
 ['数据来源', '96 个产品页规格表 + assets/js/products-data.js（name/category/applications）+ marketing/product-spec-review.csv'],
 ['基准', '已按 Desktop/A类.xlsx 覆盖产品名与 A 类规格（提交 4124714），本表反映覆盖后的最新线上状态'],
 ['结构', '全量规格 sheet：每产品一行，每个字段成对输出「当前值」与空白「更正_字段」列，直接在黄色列填写更正内容'],
 ['分组配色', '基础=蓝 / LED=绿 / 太阳能电池=黄 / 控制防护=橙 / 机械电气=紫，表头按组配色'],
 ['占位符', 'Model-specific / see rated power 表示原站无具体值，已在「待关注数」列计入，优先补全'],
 ['分类口径', '取自 products-data.js 线上真实分类，区分 Solar Yard Light 与 Solar Garden/Lawn Lights'],
 ['产品名', '取自 products-data.js，已按 A类.xlsx 全量覆盖（含原始采集标题）'],
 ['范围', '96 个在售产品；p6/p115/p116/p130/p131 已下线不列入；DB-820 与 p154 在列'],
 ['页面链接', 'https://minglulighting.com/product/<产品ID>.html'],
]
for row in notes: ws0.append(row)
ws0['A1'].font = Font(bold=True, size=14)
for r in range(2, ws0.max_row+1):
    ws0.cell(r,1).font = Font(bold=True)
    ws0.cell(r,2).alignment = Alignment(wrap_text=True, vertical='top')
ws0.column_dimensions['A'].width = 16
ws0.column_dimensions['B'].width = 115

ws = wb.create_sheet('全量规格')
head = ['序号','产品ID','产品名','分类','待关注数','页面链接']
for disp, _, grp in F:
    head += [f'当前值_{disp}', f'更正_{disp}']
ws.append(head)

# 表头配色
for ci, h in enumerate(head, 1):
    c = ws.cell(1, ci)
    c.font = Font(color='FFFFFF', bold=True)
    c.alignment = Alignment(wrap_text=True, vertical='center')
    if ci <= 6:
        c.fill = PatternFill('solid', fgColor='1F4E78')
    else:
        idx = (ci - 7) // 2
        grp = F[idx][2]
        c.fill = PatternFill('solid', fgColor=GROUP_FILL_C[grp])

YELLOW = PatternFill('solid', fgColor='FFF2CC')
GREY = PatternFill('solid', fgColor='F2F2F2')
THIN = Border(bottom=Side(style='hair', color='BFBFBF'))

for i, pid in enumerate(pages, 1):
    row = by_id.get(pid, {})
    curvals = {}
    for disp, cands, _ in F:
        curvals[disp] = getval(pid, cands, disp)
    watch = sum(1 for v in curvals.values() if not valid(v))
    line = [i, pid, meta.get(pid,{}).get('name',''), meta.get(pid,{}).get('category',''),
            watch, f'https://minglulighting.com/product/{pid}.html']
    for disp, _, _ in F:
        line += [curvals[disp], '']
    ws.append(line)
    rr = ws.max_row
    for ci in range(7, 7+2*len(F), 2):
        ws.cell(rr, ci).fill = YELLOW
    for ci, h in enumerate(head, 1):
        cc = ws.cell(rr, ci)
        cc.border = THIN
        cc.alignment = Alignment(vertical='top', wrap_text=(ci>=7))
    if watch >= 8:
        ws.cell(rr,5).fill = PatternFill('solid', fgColor='FFC7CE')

ws.freeze_panes = 'F2'
ws.auto_filter.ref = ws.dimensions
widths = [6,10,34,22,10,46] + [30,24]*len(F)
for idx, w in enumerate(widths, 1):
    ws.column_dimensions[ws.cell(1,idx).column_letter].width = w

# 字段覆盖率 sheet
ws2 = wb.create_sheet('字段覆盖率')
ws2.append(['字段','分组','有值产品数','Model-specific/空产品数','覆盖率'])
for c in ws2[1]:
    c.fill = PatternFill('solid', fgColor='1F4E78'); c.font = Font(color='FFFFFF', bold=True)
for disp, cands, grp in F:
    have = 0; empty = 0
    for pid in pages:
        v = getval(pid, cands, disp)
        if valid(v): have += 1
        else: empty += 1
    ws2.append([disp, grp, have, empty, f'{have/len(pages)*100:.0f}%'])
    ws2.cell(ws2.max_row,2).fill = PatternFill('solid', fgColor=GROUP_FILL[grp])
for idx, w in enumerate([30,16,14,24,12],1):
    ws2.column_dimensions[ws2.cell(1,idx).column_letter].width = w
ws2.freeze_panes = 'A2'
ws2.auto_filter.ref = ws2.dimensions

out = 'output/产品规格全量审查表-2026-12-08.xlsx'
wb.save(out)
print('saved', out)
print('全量规格 sheet:', ws.max_row-1, 'rows x', ws.max_column, 'cols')
print('字段数:', len(F))
