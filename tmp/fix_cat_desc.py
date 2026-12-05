# -*- coding: utf-8 -*-
"""只改分类页：按产品名精确替换 JSON-LD description，按卡片定位替换悬浮文案"""
import re, json, glob, os

src = open('tmp/fix_descriptions.py', encoding='utf-8').read()
ns = {}
exec(src[src.index('D = {'):src.index("}\n\nROOT") + 1], ns)
D = ns['D']

# 当前产品名（已改好的新名）
js = open('assets/js/products-data.js', encoding='utf-8').read()
NAME = {}
for pid in D:
    m = re.search(r'\{id:"%s",name:"([^"]*)"' % pid, js)
    NAME[pid] = m.group(1)

changed = []
for f in sorted(glob.glob('category/*.html')):
    c = open(f, encoding='utf-8').read()
    orig = c
    for pid, desc in D.items():
        nm = NAME[pid]
        # 1) JSON-LD：紧跟 name 的 description
        pat = re.compile(r'("name": "%s",\s*\n\s*"description": )"(?:[^"\\]|\\.)*"' % re.escape(nm))
        c, k = pat.subn(lambda m: m.group(1) + json.dumps(desc), c)
        # 2) 卡片悬浮文案
        marker = '../product/%s.html"' % pid
        p = c.find(marker)
        if p > 0:
            start = c.rfind('<div class="product-card">', 0, p)
            nxt = c.find('<div class="product-card">', p)
            end = nxt if nxt > 0 else len(c)
            blk = c[start:end]
            ov = re.search(r'<div class="product-card-overlay"><p>.*?</p></div>', blk, re.S)
            if ov:
                blk2 = blk[:ov.start()] + '<div class="product-card-overlay"><p>%s</p></div>' % desc + blk[ov.end():]
            else:
                bd = re.search(r'(<div class="product-card-badge">.*?</div>)', blk, re.S)
                blk2 = blk[:bd.end()] + '\n                        <div class="product-card-overlay"><p>%s</p></div>' % desc + blk[bd.end():]
            c = c[:start] + blk2 + c[end:]
        if k or p > 0:
            changed.append((f, pid, 'json%d card%s' % (k, 'Y' if p > 0 else 'N')))
    if c != orig:
        open(f, 'w', encoding='utf-8', newline='\n').write(c)

for x in changed:
    print('%-38s %-6s %s' % x)
print('pages touched:', len({x[0] for x in changed}))
