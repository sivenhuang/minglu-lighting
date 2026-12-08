"""
按 A类.xlsx 更新产品字段：产品名 / 电池类型 / 充电时间 / 工作时间 / IP防护
用法：
  python marketing/apply_a_class.py            # dry-run，只输出变更清单
  python marketing/apply_a_class.py --apply    # 实际写入
规则：Excel 字段值为空的忽略；只改已存在的字段行，不新增结构。
"""
import os, re, json, sys, shutil, datetime

APPLY = '--apply' in sys.argv
ROOT = os.getcwd()
data = json.load(open('marketing/_a_class.json', encoding='utf-8'))
changes = []   # (id, field, old, new)
errors = []

BL = ['\n']  # placeholder

# ---------- helpers ----------
def html_escape(s):
    return s.replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;').replace('>', '&gt;')

def replace_once(pat, repl, text, pid, field, flags=0):
    """替换唯一匹配；0 处或 >1 处记为异常，不修改。"""
    ms = list(re.finditer(pat, text, flags))
    if len(ms) != 1:
        errors.append(f'{pid} {field}: 匹配数={len(ms)} (pattern={pat[:60]})')
        return text
    m = ms[0]
    old = m.group(1)
    new = repl(old, m)
    if old != new:
        changes.append((pid, field, old, new))
        return text[:m.start()] + m.group(0).replace(old, new, 1) + text[m.end():]
    return text

def update_name_html(text, pid, name):
    esc = html_escape(name)
    # title 前缀（保留原后缀）
    text = replace_once(r'<title>([^<]*)</title>',
        lambda old, m: esc + (' | ' + old.rsplit('|', 1)[1].strip() if '|' in old else ''),
        text, pid, '产品名/title')
    # h1
    text = replace_once(r'<h1[^>]*>(.*?)</h1>',
        lambda old, m: esc, text, pid, '产品名/H1', re.S)
    # og:title / twitter:title 前缀
    for attr in ['og:title', 'twitter:title']:
        pat = r'(<meta (?:property|name)="' + attr + r'" content=")([^"]*)(")'
        def mk(attr):
            def f(m):
                old = m.group(2)
                new = esc + (' | ' + old.rsplit('|', 1)[1].strip() if '|' in old else '')
                if old != new: changes.append((pid, '产品名/' + attr, old, new))
                return m.group(1) + new + m.group(3)
            return f
        ms = list(re.finditer(pat, text))
        if len(ms) != 1:
            errors.append(f'{pid} {attr}: 匹配数={len(ms)}')
        else:
            text = text[:ms[0].start()] + mk(attr)(ms[0]) + text[ms[0].end():]
    # JSON-LD Product name（紧跟 @type Product）
    text = replace_once(r'("@type":\s*"Product",\s*\n\s*"name":\s*")([^"]*)(")',
        lambda old, m: esc, text, pid, '产品名/JSONLD-Product') if False else text
    # 上面 replace_once 取 group(1) 不适用，单独处理
    ms = list(re.finditer(r'("@type":\s*"Product",\s*\n\s*"name":\s*")([^"]*)(")', text))
    if len(ms) != 1:
        errors.append(f'{pid} JSONLD-Product: 匹配数={len(ms)}')
    else:
        m = ms[0]; old = m.group(2)
        if old != name:
            changes.append((pid, '产品名/JSONLD-Product', old, name))
            text = text[:m.start()] + m.group(1) + esc + m.group(3) + text[m.end():]
    # JSON-LD BreadcrumbList 最后一项（item 指向本产品页）
    url = f'https://minglulighting.com/product/{pid}.html'
    ms = list(re.finditer(r'("name":\s*")([^"]*)(",\s*\n\s*"item":\s*"' + re.escape(url) + r'")', text))
    if len(ms) != 1:
        errors.append(f'{pid} JSONLD-Breadcrumb: 匹配数={len(ms)}')
    else:
        m = ms[0]; old = m.group(2)
        if old != name:
            changes.append((pid, '产品名/JSONLD-Breadcrumb', old, name))
            text = text[:m.start()] + m.group(1) + esc + m.group(3) + text[m.end():]
    return text

def update_spec(text, pid, field, xlsval):
    esc = html_escape(xlsval)
    if field == 'battery':
        # Battery 组下的 Type 行
        pats = [r'(<tr><td>Type</td><td>)([^<]*)(</td></tr>)']
        # 需定位 Battery 组，用分段处理
        m = re.search(r'(<tr class="spec-group"><td colspan="2">Battery</td></tr>)(.*?)(?=<tr class="spec-group">|</tbody>)', text, re.S)
        if not m:
            return text  # DB-820 无独立 Battery 组，跳过
        seg = m.group(2)
        t = re.search(r'(<tr><td>Type</td><td>)([^<]*)(</td></tr>)', seg)
        if not t:
            return text
        old = t.group(2)
        if old != xlsval:
            changes.append((pid, '电池类型', old, xlsval))
            newseg = seg[:t.start()] + t.group(1) + esc + t.group(3) + seg[t.end():]
            text = text[:m.start()] + m.group(1) + newseg + text[m.end():]
        return text
    labels = {
        'charging': ['Charging'],
        'working': ['Working Time'],
        'ip': ['Ingress / Impact Protection', 'Ingress Protection'],
    }[field]
    for label in labels:
        pat = r'(<tr><td>' + re.escape(label) + r'</td><td>)([^<]*)(</td></tr>)'
        ms = list(re.finditer(pat, text))
        if len(ms) == 0: continue
        if len(ms) > 1:
            errors.append(f'{pid} {field}: {label} 匹配数={len(ms)}')
            return text
        m = ms[0]; old = m.group(2)
        if old != xlsval:
            changes.append((pid, field, old, xlsval))
            text = text[:m.start()] + m.group(1) + esc + m.group(3) + text[m.end():]
        return text
    return text

# ---------- 处理 HTML ----------
for r in data:
    pid = r['id']
    f = f'product/{pid}.html'
    if not os.path.exists(f):
        errors.append(f'{pid}: 页面缺失 {f}')
        continue
    text = open(f, encoding='utf-8').read()
    orig = text
    text = update_name_html(text, pid, r['name'])
    if r['battery']:  text = update_spec(text, pid, 'battery', r['battery'])
    if r['charging']: text = update_spec(text, pid, 'charging', r['charging'])
    if r['working']:  text = update_spec(text, pid, 'working', r['working'])
    if r['ip']:       text = update_spec(text, pid, 'ip', r['ip'])
    if text != orig and APPLY:
        open(f, 'w', encoding='utf-8').write(text)

# ---------- 处理 data.js ----------
js = open('assets/js/products-data.js', encoding='utf-8').read()
js_orig = js
for r in data:
    pid, name = r['id'], r['name']
    pat = r'(\{id:"' + re.escape(pid) + r'",name:")([^"]*)(")'
    ms = list(re.finditer(pat, js))
    if len(ms) != 1:
        errors.append(f'{pid} data.js name: 匹配数={len(ms)}')
        continue
    m = ms[0]; old = m.group(2)
    if old != name:
        changes.append((pid, 'data.js/name', old, name))
        esc = name.replace('\\', '\\\\').replace('"', '\\"')
        js = js[:m.start()] + m.group(1) + esc + m.group(3) + js[m.end():]
if js != js_orig and APPLY:
    open('assets/js/products-data.js', 'w', encoding='utf-8').write(js)

# ---------- 报告 ----------
from collections import Counter
cnt = Counter(c[1].split('/')[0] for c in changes)
print('模式:', 'APPLY 已写入' if APPLY else 'DRY-RUN 未写入')
print('变更统计:', dict(cnt))
print('总变更:', len(changes))
print('异常:', len(errors))
for e in errors: print('  ERR', e)
print('\n--- 规格字段变更 ---')
for pid, field, old, new in changes:
    if '/' not in field:
        print(f'  {pid:>7} [{field}] {old!r} -> {new!r}')
print('\n--- 产品名变更（前 20）---')
for pid, field, old, new in [c for c in changes if '产品名' in c[1] or 'data.js' in c[1]][:20]:
    print(f'  {pid:>7} [{field}]\n     OLD {old}\n     NEW {new}')
