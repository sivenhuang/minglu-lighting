"""
统一 72 款太阳能产品页规格表，以 p134 为模板。

规则（用户 2026-12-09 更新）：
1. General 组 Power = 原 Rated Power（General 与 LED 同时存在时取 LED 值），放在 Model 下
2. Solar Panel 组 Power 改名 Solar Panel Power
3. p134 字段改名：Ingress / Impact Protection → Waterproof；Lamp Size → Product Size；
   Package Size → Packaging Size；Mounting Height → Installation height；
   Pole Spacing → Installation spacing
4. 只保留 6 大项，模板外字段（Mast/Trailer/Deployment 等）删除

用法：
    python marketing/unify_solar_specs.py          # dry-run
    python marketing/unify_solar_specs.py --apply  # 写入
    python marketing/unify_solar_specs.py --preview p134
"""
import re, glob, sys, collections

APPLY = '--apply' in sys.argv

TEMPLATE = [
    ('General', ['Model', 'Power', 'Material', 'Color Options', 'Certifications', 'Warranty']),
    ('Solar Panel', ['Type', 'Solar Panel Power', 'Lifespan']),
    ('Battery', ['Type', 'Capacity', 'Lifespan']),
    ('LED Light', ['LED Chip', 'Efficacy', 'Initial Luminous Flux',
                   'Color Temperature', 'Beam Angle', 'Lifespan']),
    ('Control & Performance', ['Charging', 'Backup / Discharge', 'Working Time',
                               'Control System', 'Working Temperature', 'Waterproof']),
    ('Mechanical', ['Product Size', 'Packaging Size', 'Net / Gross Weight',
                    'Installation height', 'Installation spacing']),
]

PLACEHOLDER = {
    ('Solar Panel', 'Type'): 'High-efficiency monocrystalline silicon',
    ('Solar Panel', 'Solar Panel Power'): 'Model-specific',
    ('Solar Panel', 'Lifespan'): '10 years',
    ('Battery', 'Type'): 'LiFePO4',
    ('Battery', 'Capacity'): 'Model-specific',
    ('Battery', 'Lifespan'): '5 years',
    ('LED Light', 'Efficacy'): 'Model-specific',
    ('LED Light', 'Initial Luminous Flux'): 'Model-specific',
    ('LED Light', 'Color Temperature'): '3000K-6500K (optional)',
    ('LED Light', 'Beam Angle'): 'Model-specific',
    ('LED Light', 'Lifespan'): '100,000 hours',
    ('Mechanical', 'Product Size'): 'Model-specific',
    ('Mechanical', 'Packaging Size'): 'Model-specific',
    ('Mechanical', 'Net / Gross Weight'): 'Model-specific',
    ('Mechanical', 'Installation height'): 'Model-specific',
    ('Mechanical', 'Installation spacing'): 'Model-specific',
}

SPECIAL = {'Deployment', 'Trailer Size', 'Mast', 'Illumination Coverage',
           'Bracket', 'Applications', 'Mobility', 'Warranty'}

TBODY_RE = re.compile(r'(<table class="spec-table">\s*<tbody>)(.*?)(</tbody>)', re.S)
ROW_RE = re.compile(r'<tr><td>([^<]+)</td><td>(.*?)</td></tr>')
GROUP_RE = re.compile(r'spec-group"><td colspan="2">([^<]+)')


def parse(html):
    m = TBODY_RE.search(html)
    if not m:
        return None, []
    rows, cur = [], None
    for line in m.group(2).split('\n'):
        gm = GROUP_RE.search(line)
        if gm:
            cur = gm.group(1).replace('&amp;', '&')
            rows.append(('G', cur, None, None))
            continue
        rm = ROW_RE.search(line)
        if rm:
            rows.append(('F', cur, rm.group(1).strip(), rm.group(2).strip()))
    return m, rows


def map_field(group, label):
    if group == 'General':
        if label == 'Model':
            return ('General', 'Model')
        if label in ('Rated Power', 'LED Power', 'Power'):
            return ('General', 'Power')
        if label in ('Material', 'Color Options', 'Certifications', 'Warranty'):
            return ('General', label)
        if label == 'LED Chip':
            return ('LED Light', 'LED Chip')
        if label in ('Luminous Flux', 'Initial Luminous Flux'):
            return ('LED Light', 'Initial Luminous Flux')
    if group == 'Solar Panel':
        if label == 'Type':
            return ('Solar Panel', 'Type')
        if label in ('Power', 'Solar Panel Power'):
            return ('Solar Panel', 'Solar Panel Power')
        if label == 'Lifespan':
            return ('Solar Panel', 'Lifespan')
    if group == 'Solar Panel & Battery':
        if label == 'Solar Panel':
            return ('Solar Panel', 'Type')
        if label == 'Battery':
            return ('Battery', 'Capacity')
    if group == 'Battery':
        if label == 'Type':
            return ('Battery', 'Type')
        if label in ('Capacity', 'Battery'):
            return ('Battery', 'Capacity')
        if label == 'Lifespan':
            return ('Battery', 'Lifespan')
        if label == 'Charging':
            return ('Control & Performance', 'Charging')
        if label == 'Working Time':
            return ('Control & Performance', 'Working Time')
        if label in ('Backup', 'Backup / Discharge'):
            return ('Control & Performance', 'Backup / Discharge')
    if group == 'LED Light':
        if label == 'LED Chip':
            return ('LED Light', 'LED Chip')
        if label in ('Rated Power', 'LED Power'):
            return ('General', 'Power')  # LED 值优先
        if label == 'Efficacy':
            return ('LED Light', 'Efficacy')
        if label in ('Initial Luminous Flux', 'Luminous Flux'):
            return ('LED Light', 'Initial Luminous Flux')
        if label == 'Color Temperature':
            return ('LED Light', 'Color Temperature')
        if label == 'Beam Angle':
            return ('LED Light', 'Beam Angle')
        if label == 'Lifespan':
            return ('LED Light', 'Lifespan')
    if group == 'Control & Performance':
        m = {'Charging': 'Charging', 'Backup / Discharge': 'Backup / Discharge',
             'Backup': 'Backup / Discharge', 'Working Time': 'Working Time',
             'Control System': 'Control System', 'Control Modes': 'Control System',
             'Working Temperature': 'Working Temperature',
             'Ingress / Impact Protection': 'Waterproof',
             'Ingress Protection': 'Waterproof',
             'Waterproof': 'Waterproof'}
        if label in m:
            return ('Control & Performance', m[label])
    if group == 'Mechanical':
        m = {'Lamp Size': 'Product Size', 'Lamp Body Size': 'Product Size',
             'Dimensions (Lamp)': 'Product Size', 'Dimensions': 'Product Size',
             'Product Size': 'Product Size',
             'Package Size': 'Packaging Size', 'Carton Size': 'Packaging Size',
             'Packaging Size': 'Packaging Size',
             'Net / Gross Weight': 'Net / Gross Weight', 'Net Weight': 'Net / Gross Weight',
             'Mounting Height': 'Installation height', 'Installation height': 'Installation height',
             'Pole Spacing': 'Installation spacing', 'Installation spacing': 'Installation spacing'}
        if label in m:
            return ('Mechanical', m[label])
    # 模板外字段按用户要求删除，不保留 Additional 组
    return None


def esc(s):
    return s.replace('&', '&amp;')


def build(rows):
    vals = {}      # (group, field) -> (value, source_group)
    extra = []
    unmapped = []
    for typ, group, label, value in rows:
        if typ != 'F':
            continue
        dest = map_field(group, label)
        if not dest:
            unmapped.append((group, label, value))
            continue
        if dest[0] == 'SPECIAL':
            extra.append((label, value))
            continue
        old = vals.get(dest)
        # LED 组功率优先于 General 组
        if old and old[1] == 'LED Light' and group != 'LED Light':
            continue
        vals[dest] = (value, group)

    lines = []
    ph_count = collections.Counter()
    for gname, fields in TEMPLATE:
        lines.append('                        <tr class="spec-group"><td colspan="2">%s</td></tr>'
                     % esc(gname))
        for f in fields:
            key = (gname, f)
            if key in vals:
                v = vals[key][0]
            else:
                v = PLACEHOLDER.get(key, 'Model-specific')
                if f == 'Efficacy':
                    chip = vals.get(('LED Light', 'LED Chip'), ('', ''))[0]
                    mm = re.search(r'(\d+)\s*lm/W', chip, re.I)
                    if mm:
                        v = mm.group(0)
                ph_count[f] += 1
            lines.append('                        <tr><td>%s</td><td>%s</td></tr>' % (esc(f), v))
    if extra:
        lines.append('                        <tr class="spec-group"><td colspan="2">Additional</td></tr>')
        for label, value in extra:
            lines.append('                        <tr><td>%s</td><td>%s</td></tr>' % (esc(label), value))
    return '\n'.join(lines), unmapped, ph_count


changed, unchanged, problems = [], [], []
total_ph = collections.Counter()
total_unmapped = []

for path in sorted(glob.glob('product/*.html')):
    pid = path.replace('\\', '/').split('/')[-1].replace('.html', '')
    html = open(path, encoding='utf-8', errors='ignore').read()
    m, rows = parse(html)
    if not m:
        problems.append((pid, 'NO_SPEC_TABLE'))
        continue
    groups = set(r[1] for r in rows if r[0] == 'G')
    if not any('Solar Panel' in g for g in groups):
        continue  # 非太阳能产品
    body, unmapped, ph = build(rows)
    total_ph.update(ph)
    if unmapped:
        total_unmapped.append((pid, unmapped))
    old_body = m.group(2)
    # 标准化比较：忽略首尾空白
    if old_body.strip() == body.strip():
        unchanged.append(pid)
        continue
    new_html = html[:m.start(2)] + '\n' + body + '\n                    ' + html[m.end(2):]
    changed.append((pid, path, new_html, len(rows), ph))

if '--preview' in sys.argv:
    target = 'p134'
    for pid, path, new_html, _, _ in changed:
        if pid == target:
            m2 = TBODY_RE.search(new_html)
            print('=== %s 生成结果 ===' % target)
            print(m2.group(2).strip())
            sys.exit(0)

print('太阳能产品页: %d' % (len(changed) + len(unchanged)))
print('需更新: %d  已一致: %d  异常: %d' % (len(changed), len(unchanged), len(problems)))
print()
print('=== 占位值填充统计 ===')
for k, v in total_ph.most_common():
    print(str(v).rjust(4), k)
print()
print('=== 模板外字段（按用户要求删除）===')
if total_unmapped:
    for pid, items in total_unmapped[:20]:
        print(pid, items[:6])
else:
    print('无')
print()
print('=== 样例变更（前 3 款）===')
for pid, path, _, _, ph in changed[:3]:
    print(pid, '占位:', dict(ph))

if APPLY:
    for pid, path, new_html, _, _ in changed:
        open(path, 'w', encoding='utf-8').write(new_html)
    print('\n已写入 %d 个文件' % len(changed))
else:
    print('\n[DRY-RUN] 未写入。加 --apply 执行。')
