"""
按非太阳能产品规格审查表的「更正_」列更新 24 款产品页规格值。

规则：
- 只写入已填写（非空）的更正单元格；空列忽略
- 按 (分组 / 字段) 精确定位，跨组同名字段不混淆
- 单元格内换行 \\n 转空格，避免破坏 HTML 表格行结构
- <br/>、纯 "-" 等用户填写内容原样保留
- dry-run 默认；--apply 写入

用法：
    python marketing/apply_nonsolar_edits.py
    python marketing/apply_nonsolar_edits.py --apply
    python marketing/apply_nonsolar_edits.py --xlsx <path> --apply
"""
import re, glob, sys, collections
import openpyxl

APPLY = '--apply' in sys.argv
XLSX = 'output/非太阳能产品规格审查表-2026-12-09.xlsx'
if '--xlsx' in sys.argv:
    XLSX = sys.argv[sys.argv.index('--xlsx') + 1]
print('数据源:', XLSX)

wb = openpyxl.load_workbook(XLSX, read_only=True)
ws = wb['规格审查']
hdr = [c.value for c in ws[1]]
corr = [(h, i) for i, h in enumerate(hdr) if h and h.startswith('更正_')]

edits = {}
for row in ws.iter_rows(min_row=2, values_only=True):
    pid = row[1]
    for h, i in corr:
        v = row[i]
        if v is not None and str(v).strip():
            edits[(pid, h[len('更正_'):])] = str(v)

TBODY = re.compile(r'(<table class="spec-table">\s*<tbody>)(.*?)(</tbody>)', re.S)
GROUP = re.compile(r'<tr class="spec-group"><td colspan="2">([^<]+)</td></tr>')
ROW = re.compile(r'<tr><td>(.*?)</td><td>(.*?)</td></tr>', re.S)


def norm(v):
    return v.replace('\r', ' ').replace('\n', ' ')


changed, nofall, same = [], [], []
for path in sorted(glob.glob('product/*.html')):
    pid = path.replace('\\', '/').split('/')[-1].replace('.html', '')
    html = open(path, encoding='utf-8', errors='ignore').read()
    m = TBODY.search(html)
    if not m:
        continue
    body = m.group(2)
    lines = body.split('\n')
    cur, hits = '', 0
    new_lines = []
    for line in lines:
        gm = GROUP.search(line)
        if gm:
            cur = gm.group(1).replace('&amp;', '&')
            new_lines.append(line)
            continue
        rm = ROW.search(line)
        if not rm:
            new_lines.append(line)
            continue
        label = rm.group(1)
        key = (pid, '%s / %s' % (cur, label))
        if key not in edits:
            new_lines.append(line)
            continue
        want = norm(edits[key]).strip()
        old = norm(rm.group(2)).strip()
        if old == want:
            new_lines.append(line)
            continue
        new_line = line[:rm.start(2)] + edits[key].replace('\r', ' ').replace('\n', ' ') + line[rm.end(2):]
        new_lines.append(new_line)
        hits += 1
    # 检查是否有该产品的更正字段未找到落点
    prod_keys = {f for (p, f) in edits if p == pid}
    seen = set()
    cur = ''
    for line in lines:
        gm = GROUP.search(line)
        if gm:
            cur = gm.group(1).replace('&amp;', '&')
            continue
        rm = ROW.search(line)
        if rm:
            seen.add('%s / %s' % (cur, rm.group(1)))
    for f in prod_keys - seen:
        nofall.append((pid, f))
    if hits:
        new_body = '\n'.join(new_lines)
        new_html = html[:m.start(2)] + new_body + html[m.end(2):]
        changed.append((pid, path, new_html, hits))
    else:
        same.append(pid)

print('已填写更正单元格:', len(edits))
print('需更新产品:', len(changed), '| 已一致产品:', len(same), '| 无落点:', len(nofall))
print('实际变更数:', sum(h for _, _, _, h in changed))
if nofall:
    print('=== 无落点 ===')
    for x in nofall[:20]:
        print(' ', x)
print()
print('=== 样例（前 3 款）===')
for pid, _, _, h in changed[:3]:
    print(pid, h, '处')

if APPLY:
    for pid, path, new_html, _ in changed:
        open(path, 'w', encoding='utf-8').write(new_html)
    print('\n已写入 %d 个文件' % len(changed))
else:
    print('\n[DRY-RUN] 未写入。加 --apply 执行。')
