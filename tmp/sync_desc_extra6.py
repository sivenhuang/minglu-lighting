# -*- coding: utf-8 -*-
"""把 products-data 的 description 同步到分类页（悬浮文案 + JSON-LD）与产品页（meta/og/twitter + JSON-LD）"""
import re, json, glob

PIDS = ['p56', 'p57', 'p61', 'p141', 'p153', 'p15']
js = open('assets/js/products-data.js', encoding='utf-8').read()


def data_desc(pid):
    m = re.search(r'\{id:"%s".*?description:"((?:[^"\\]|\\.)*)"' % pid, js)
    return json.loads('"' + m.group(1) + '"')


DESC = {p: data_desc(p) for p in PIDS}

for f in sorted(glob.glob('category/*.html')):
    c = open(f, encoding='utf-8').read()
    orig = c
    for pid, desc in DESC.items():
        pat = re.compile(
            r'"description": "(?:[^"\\]|\\.)*",'
            r'(\s*\n\s*"image": "[^"]*",\s*\n\s*"url": "https://minglulighting\.com/product/%s\.html")' % pid)
        c, k = pat.subn(lambda m: '"description": ' + json.dumps(desc) + ',' + m.group(1), c)
        p = c.find('../product/%s.html"' % pid)
        card = 0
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
            card = 1
        print('%-34s %-6s json%d card%d' % (f, pid, k, card))
    if c != orig:
        open(f, 'w', encoding='utf-8', newline='\n').write(c)

for pid, desc in DESC.items():
    f = 'product/%s.html' % pid
    t = open(f, encoding='utf-8').read()
    esc = desc.replace('&', '&amp;')
    n = 0
    for pat in [r'(<meta name="description" content=")(?:[^"]*)(")',
                r'(<meta property="og:description" content=")(?:[^"]*)(")',
                r'(<meta name="twitter:description" content=")(?:[^"]*)(")']:
        t, k = re.subn(pat, lambda m: m.group(1) + esc + m.group(2), t, count=1)
        n += k
    t, k = re.subn(r'("description": ")(?:[^"\\]|\\.)*(")',
                   lambda m: m.group(1) + json.dumps(desc)[1:-1] + m.group(2), t, count=1)
    n += k
    open(f, 'w', encoding='utf-8', newline='\n').write(t)
    print(f, 'meta/json', n)
