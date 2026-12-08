"""按 output/产品规格全量审查表-2026-12-08.xlsx 的「更正_」列更新产品页规格。
用法：
  python marketing/apply_review_edits.py            # dry-run
  python marketing/apply_review_edits.py --apply    # 写入
规则：仅处理已填写的更正单元格；空值忽略；字段行不存在时在指定组新增。
"""
import os, re, html, sys, collections
import openpyxl

APPLY = '--apply' in sys.argv
XLSX = 'output/产品规格全量审查表-2026-12-08.xlsx'
wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
ws = wb['全量规格']
hdr = [c.value for c in ws[1]]
edits = collections.defaultdict(dict)
for row in ws.iter_rows(min_row=2, values_only=True):
    pid = row[1]
    for i, h in enumerate(hdr):
        if h and h.startswith('更正_') and row[i] is not None and str(row[i]).strip():
            edits[pid][h[len('更正_'):]] = str(row[i]).strip()

# 字段 -> (候选 (group,label) 列表, 新增时目标组与 label)
RULES = {
 '型号 Model':           ([('General','Model')], None),
 '材质 Material':        ([('General','Material')], None),
 '颜色 Color Options':   ([('General','Color Options')], None),
 '认证 Certifications':  ([('General','Certifications')], None),
 '额定功率 Rated Power': ([('General','Rated Power'),('LED Light','Rated Power'),('General','LED Power')],
                          ('LED Light','Rated Power')),
 '光通量 Luminous Flux': ([('General','Luminous Flux'),('LED Light','Initial Luminous Flux')],
                          ('LED Light','Initial Luminous Flux')),
}
CHANGES = []
ERRORS = []

def esc(s):
    return html.escape(s, quote=False)

def set_row(text, pid, fld, cands, newv, insert):
    """替换全部候选行；无落点则按 insert 新增。"""
    lines = text.split('\n')
    hit = 0
    for idx, line in enumerate(lines):
        m = re.match(r'^(\s*)<tr><td>([^<]+)</td><td>([^<]*)</td></tr>\s*$', line)
        if not m: continue
        label = html.unescape(m.group(2)).strip()
        # 需确认所在组
        grp = ''
        for j in range(idx-1, -1, -1):
            gm = re.search(r'<tr class="spec-group"><td colspan="2">([^<]+)</td></tr>', lines[j])
            if gm:
                grp = html.unescape(gm.group(1)).strip(); break
            if '<table class="spec-table">' in lines[j]: break
        if any((grp, label) == key for key in cands):
            old = html.unescape(m.group(3)).strip()
            if old != newv:
                CHANGES.append((pid, fld, old, newv, 'replace'))
                lines[idx] = m.group(1) + '<tr><td>' + m.group(2) + '</td><td>' + esc(newv) + '</td></tr>'
            hit += 1
    if hit:
        return '\n'.join(lines)
    # 新增行
    if not insert:
        ERRORS.append(f'{pid} {fld}: 无落点且不新增')
        return text
    group, label = insert
    # 定位 group 行，在其后首行插入
    for idx, line in enumerate(lines):
        gm = re.search(r'<tr class="spec-group"><td colspan="2">' + re.escape(group) + r'</td></tr>', line)
        if gm:
            indent = re.match(r'^(\s*)', line).group(1)
            newline = f'{indent}<tr><td>{label}</td><td>{esc(newv)}</td></tr>'
            lines.insert(idx+1, newline)
            CHANGES.append((pid, fld, '(无)', newv, 'insert'))
            return '\n'.join(lines)
    ERRORS.append(f'{pid} {fld}: 组 {group} 不存在，无法新增')
    return text

for pid, vals in edits.items():
    f = f'product/{pid}.html'
    if not os.path.exists(f):
        ERRORS.append(f'{pid}: 页面不存在'); continue
    text = open(f, encoding='utf-8').read()
    orig = text
    for fld, newv in vals.items():
        if fld not in RULES:
            ERRORS.append(f'{pid} {fld}: 未知字段'); continue
        cands, insert = RULES[fld]
        text = set_row(text, pid, fld, cands, newv, insert)
    if text != orig and APPLY:
        open(f, 'w', encoding='utf-8').write(text)

print('模式:', 'APPLY 已写入' if APPLY else 'DRY-RUN 未写入')
print('填写单元格:', sum(len(v) for v in edits.values()), '产品数:', len(edits))
print('变更:', len(CHANGES), '（replace', sum(1 for c in CHANGES if c[4]=='replace'),
      '/ insert', sum(1 for c in CHANGES if c[4]=='insert'), '）')
print('异常:', len(ERRORS))
for e in ERRORS[:30]: print('  ERR', e)
print('\n--- 新增行明细 ---')
for c in CHANGES:
    if c[4]=='insert': print(f'  {c[0]:>7} [{c[1]}] -> {c[3]}')
print('\n--- 变更样例（前 25）---')
for c in CHANGES[:25]:
    print(f'  {c[0]:>7} [{c[1]}] {c[2]!r} -> {c[3]!r}')
