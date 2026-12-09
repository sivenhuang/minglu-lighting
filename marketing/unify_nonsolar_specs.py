# -*- coding: utf-8 -*-
"""
统一 24 款非太阳能产品（LED路灯/投光灯/工矿灯）规格表，以 p110 为模板。

p110 模板（4 组 18 字段）：
  General: Model / Power / Material / Certifications / Warranty / Waterproof / Working Temperature
  Electrical: Input Voltage / Power Factor / Driver / Dimming
  LED Light: LED Chip / Efficacy / Color Temperature / Beam Angle
  Dimensions: Product Size / Packaging Size / Net / Gross Weight

映射规则：
  Model               <- 原 Model（各产品原值）
  Power               <- 原 Rated Power（16款有值）；无则 Model-specific
  Material/Certifications/Warranty/Working Temperature <- 原值
  Waterproof          <- 原 Ingress Protection（IP65）
  Efficacy            <- 180LM/W（照抄 p110）
  Product Size / Packaging Size / Net / Gross Weight <- Model-specific（照抄 p110）
  删除：Color Options / Initial Luminous Flux / Performance 组 /
        Mechanical 组下 Mounting / Dimensions / Net Weight

用法：
  python marketing/unify_nonsolar_specs.py            # dry-run
  python marketing/unify_nonsolar_specs.py --preview   # 预览 p105
  python marketing/unify_nonsolar_specs.py --apply     # 写入
"""
import re, glob, os, sys, html

APPLY = '--apply' in sys.argv
PREVIEW = '--preview' in sys.argv

# 目标模板（组 -> 字段列表），顺序即渲染顺序
TEMPLATE = [
    ('General', ['Model', 'Power', 'Material', 'Certifications', 'Warranty',
                 'Waterproof', 'Working Temperature']),
    ('Electrical', ['Input Voltage', 'Power Factor', 'Driver', 'Dimming']),
    ('LED Light', ['LED Chip', 'Efficacy', 'Color Temperature', 'Beam Angle']),
    ('Dimensions', ['Product Size', 'Packaging Size', 'Net / Gross Weight']),
]
TOTAL_FIELDS = sum(len(f) for _, f in TEMPLATE)

# 目标字段的默认值（新增字段；有原值的字段用原值覆盖）
DEFAULTS = {
    'Power': 'Model-specific',
    'Waterproof': 'IP65',
    'Efficacy': '180LM/W',
    'Product Size': 'Model-specific',
    'Packaging Size': 'Model-specific',
    'Net / Gross Weight': 'Model-specific',
}
# 旧字段 -> 目标字段（值继承）
INHERIT = {
    ('General', 'Rated Power'): ('General', 'Power'),
    ('Performance', 'Ingress Protection'): ('General', 'Waterproof'),
    ('Performance', 'Working Temperature'): ('General', 'Working Temperature'),
}

# 识别非太阳能产品
s = open('assets/js/products-data.js', encoding='utf-8').read()
nonsolar = set()
for m in re.finditer(r'\{id:"([^"]+)"', s):
    pid = m.group(1); seg = s[m.start():m.start()+3000]
    cs = re.search(r'categorySlug:"([^"]+)"', seg)
    if cs and not cs.group(1).startswith('solar'):
        nonsolar.add(pid)

ROW_RE = re.compile(r'<tr><td>([^<]*)</td><td>(.*?)</td></tr>', re.S)
GRP_RE = re.compile(r'<tr class="spec-group"><td colspan="2">([^<]+)</td></tr>')

def parse_table(body):
    """返回 {(group,label): value}，按出现顺序覆盖"""
    out = {}; cur = None
    for line in body.split('\n'):
        gm = GRP_RE.search(line)
        if gm: cur = gm.group(1); continue
        rm = ROW_RE.search(line)
        if rm and cur:
            out[(cur, rm.group(1))] = rm.group(2)
    return out

def is_target(body):
    """已是目标结构：包含 Dimensions 组 + Waterproof + Efficacy + Net / Gross Weight"""
    return ('<td colspan="2">Dimensions</td>' in body and
            '<td>Waterproof</td>' in body and
            '<td>Efficacy</td>' in body and
            '<td>Net / Gross Weight</td>' in body)

def build_values(src):
    v = {}
    # 通用：同名同组直接继承
    for (g, lab), val in src.items():
        key = (g, lab)
        if key in INHERIT:
            v[INHERIT[key]] = val
        elif any(g == tg and lab in fl for tg, fl in TEMPLATE):
            v[(g, lab)] = val
    # 默认值补齐
    for g, fl in TEMPLATE:
        for lab in fl:
            if (g, lab) not in v and lab in DEFAULTS:
                v[(g, lab)] = DEFAULTS[lab]
    return v

def render(v):
    lines = []
    for g, fl in TEMPLATE:
        lines.append('                        <tr class="spec-group"><td colspan="2">%s</td></tr>' % g)
        for lab in fl:
            val = v.get((g, lab), 'Model-specific')
            lines.append('                        <tr><td>%s</td><td>%s</td></tr>' % (lab, val))
    return '\n'.join(lines)

changed = []; unchanged = []; issues = []; preview_out = []
for f in sorted(glob.glob('product/*.html')):
    pid = os.path.basename(f).replace('.html', '')
    if pid not in nonsolar: continue
    h = open(f, encoding='utf-8').read()
    m = re.search(r'(<table class="spec-table">\s*<tbody>)(.*?)(\s*</tbody>\s*</table>)', h, re.S)
    if not m:
        issues.append((pid, '无 spec-table')); continue
    body = m.group(2)
    if is_target(body):
        unchanged.append(pid); continue
    src = parse_table(body)
    if not src:
        issues.append((pid, '解析为空')); continue
    vals = build_values(src)
    missing = [(g, l) for g, fl in TEMPLATE for l in fl if (g, l) not in vals]
    if missing:
        issues.append((pid, '缺值:' + str(missing))); continue
    new_body = '\n' + render(vals) + '\n                    '
    if PREVIEW and not preview_out:
        preview_out.append((pid, render(vals)))
    if APPLY:
        h2 = h[:m.start(2)] + new_body + h[m.end(2):]
        open(f, 'w', encoding='utf-8').write(h2)
    changed.append(pid)

if PREVIEW and preview_out:
    pid, rendered = preview_out[0]
    print('=== 预览 %s ===' % pid)
    for line in rendered.split('\n'):
        print(line.strip()[:160])
else:
    print('模式:', 'APPLY(已写入)' if APPLY else 'dry-run')
    print('非太阳能产品:', len(nonsolar))
    print('需更新:', len(changed), ','.join(changed))
    print('已符合模板:', len(unchanged), ','.join(unchanged))
    print('异常:', issues)
