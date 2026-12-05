# -*- coding: utf-8 -*-
"""按 xlsx 对照表更新产品标题与悬浮文案（data / 分类页卡片 / 产品页 meta / 相关卡片）"""
import json, re, glob, os, html
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

rows = json.load(open('tmp/products_table_from_sheet.json', encoding='utf-8'))
by_id = {r['产品ID']: r for r in rows}
TITLE = {k: r['标题（卡片/列表显示）'] for k, r in by_id.items()}
DESC = {k: r['悬浮文案（列表页）'] for k, r in by_id.items()}

def esc(t):
    return html.escape(html.unescape(t), quote=False)

def wa(t):
    return quote(t, safe='')

log = []

# ---------- 1. products-data.js ----------
p = 'assets/js/products-data.js'
s = open(p, encoding='utf-8').read()
for pid, name in TITLE.items():
    i = s.find('{id:"%s"' % pid)
    assert i > 0, pid
    j = s.find('{id:"', i + 5)
    seg = s[i:j] if j > 0 else s[i:]
    orig_len = len(seg)
    for key, val in [('name', name), ('description', DESC[pid])]:
        pat = re.compile(r'\b%s:"(?:[^"\\]|\\.)*"' % key)
        seg, n = pat.subn(lambda m: key + ':' + json.dumps(val, ensure_ascii=False), seg, count=1)
        assert n == 1, (pid, key)
    # shortName 与卡片显示名同步（p97 等）
    if re.search(r'\bshortName:"(?:[^"\\]|\\.)*"', seg):
        seg = re.sub(r'\bshortName:"(?:[^"\\]|\\.)*"',
                     lambda m: 'shortName:' + json.dumps(name, ensure_ascii=False), seg, count=1)
    s = s[:i] + seg + s[i + orig_len:]
open(p, 'w', encoding='utf-8', newline='\n').write(s)
log.append(('data', len(TITLE)))

# ---------- 2. 分类页卡片与 ItemList JSON-LD ----------
for f in glob.glob('category/*.html'):
    c = open(f, encoding='utf-8').read()
    orig = c
    for pid, name in TITLE.items():
        marker = '../product/%s.html' % pid
        ppos = c.find(marker)
        if ppos < 0:
            continue
        start = c.rfind('<div class="product-card">', 0, ppos)
        nxt = c.find('<div class="product-card">', ppos)
        end = nxt if nxt > 0 else len(c)
        blk = c[start:end]
        blk2 = blk
        # img alt
        blk2 = re.sub(r'(<img[^>]*\salt=")[^"]*(")', lambda m: m.group(1) + esc(name) + m.group(2), blk2, count=1)
        # h3 title
        blk2 = re.sub(r'(class="product-card-title"[^>]*>)[^<]*(</a>)',
                      lambda m: m.group(1) + esc(name) + m.group(2), blk2, count=1)
        # overlay
        blk2 = re.sub(r'(<div class="product-card-overlay"><p>)[^<]*(</p></div>)',
                      lambda m: m.group(1) + esc(DESC[pid]) + m.group(2), blk2, count=1)
        # WhatsApp 预填
        blk2 = re.sub(r'(need%20a%20quote%20for%%3A%%20)[^"]*(")',
                      lambda m: m.group(1) + wa(name) + m.group(2), blk2, count=1)
        c = c[:start] + blk2 + c[end:]
        # JSON-LD：按 url 锚定替换 name + description
        pat = re.compile(
            r'("name": )"(?:[^"\\]|\\.)*",(\s*\n\s*"description": )"(?:[^"\\]|\\.)*",'
            r'(\s*\n\s*"image": "[^"]*",\s*\n\s*"url": "https://minglulighting\.com/product/%s\.html")' % re.escape(pid))
        c, n = pat.subn(lambda m: m.group(1) + json.dumps(name, ensure_ascii=False) + ',' +
                        m.group(2) + json.dumps(DESC[pid], ensure_ascii=False) + ',' + m.group(3), c, count=1)
        log.append((f, '%s json%d' % (pid, n)))
    if c != orig:
        open(f, 'w', encoding='utf-8', newline='\n').write(c)

# ---------- 3. 产品页 description 同步（meta / og / twitter / JSON-LD）----------
for pid, desc in DESC.items():
    f = 'product/%s.html' % pid
    if not os.path.exists(f):
        continue
    t = open(f, encoding='utf-8').read()
    e = esc(desc)
    for pat in [r'(<meta name="description" content=")[^"]*(")',
                r'(<meta property="og:description" content=")[^"]*(")',
                r'(<meta name="twitter:description" content=")[^"]*(")']:
        t = re.sub(pat, lambda m: m.group(1) + e + m.group(2), t, count=1)
    t = re.sub(r'("description": ")(?:[^"\\]|\\.)*(")',
               lambda m: m.group(1) + json.dumps(desc, ensure_ascii=False)[1:-1] + m.group(2), t, count=1)
    open(f, 'w', encoding='utf-8', newline='\n').write(t)

# ---------- 4. 其它产品页里的相关产品静态卡片 ----------
changed_cards = 0
for f in glob.glob('product/*.html'):
    t = open(f, encoding='utf-8').read()
    o = t
    for pid, name in TITLE.items():
        pat = re.compile(r'(<a href="(?:p[^"/]*|../product/)?%s\.html" class="product-card-link">[\s\S]*?)' % re.escape(pid))
        m = pat.search(t)
        if not m:
            continue
        seg = m.group(1)
        seg2 = re.sub(r'(<img[^>]*\salt=")[^"]*(")', lambda x: x.group(1) + esc(name) + x.group(2), seg, count=1)
        seg2 = re.sub(r'(class="product-card-title"[^>]*>)[^<]*(</a>)',
                      lambda x: x.group(1) + esc(name) + x.group(2), seg2, count=1)
        seg2 = re.sub(r'(need%20a%20quote%20for%%3A%%20)[^"]*(")',
                      lambda x: x.group(1) + wa(name) + x.group(2), seg2, count=1)
        t = t[:m.start()] + seg2 + t[m.end():]
        changed_cards += 1
    if t != o:
        open(f, 'w', encoding='utf-8', newline='\n').write(t)

print('data rows', len(TITLE), 'category entries', sum(1 for x in log if len(x) > 1 and str(x[1]).startswith('p')), 'related cards', changed_cards)
