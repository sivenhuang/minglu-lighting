# -*- coding: utf-8 -*-
"""分类页：悬浮文案 + ItemList JSON-LD description（URL 锚定，避免同名产品串写）"""
import re, json, glob

src = open('tmp/fix_descriptions.py', encoding='utf-8').read()
ns = {}
exec(src[src.index('D = {'):src.index("}\n\nROOT") + 1], ns)
D = ns['D']

js = open('assets/js/products-data.js', encoding='utf-8').read()


def data_desc(pid):
    m = re.search(r'\{id:"%s".*?description:"((?:[^"\\]|\\.)*)"' % pid, js)
    return m.group(1) if m else None


# 只补这 6 个额外脏条目的 JSON-LD（用其自身数据描述）
EXTRA = ['p56', 'p57', 'p61', 'p141', 'p153', 'p15']

rows = []
for f in sorted(glob.glob('category/*.html')):
    c = open(f, encoding='utf-8').read()
    orig = c

    targets = dict(D)
    for pid in EXTRA:
        targets[pid] = data_desc(pid)

    for pid, desc in targets.items():
        # --- JSON-LD：description 紧跟 image + url（该 pid 专属） ---
        pat = re.compile(
            r'"description": "(?:[^"\\]|\\.)*",'
            r'(\s*\n\s*"image": "[^"]*",\s*\n\s*"url": "https://minglulighting\.com/product/%s\.html")' % pid)
        c, k = pat.subn(lambda m: '"description": ' + json.dumps(desc) + ',' + m.group(1), c)

        # --- 悬浮文案（仅当该卡在此页） ---
        card = 0
        p = c.find('../product/%s.html"' % pid)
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

        if k or card:
            rows.append((f.replace('\\', '/'), pid, 'json%d card%d' % (k, card)))

    if c != orig:
        open(f, 'w', encoding='utf-8', newline='\n').write(c)

for r in rows:
    print('%-36s %-6s %s' % r)
print('rows', len(rows))
