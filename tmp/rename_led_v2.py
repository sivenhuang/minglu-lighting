import re, json

NAMES = {
    'p105': 'Minglu LED Street Light Modular',
    'p106': 'Minglu LED Street Light Modular 6-100W',
    'p107': 'Minglu LED Street Light 150W',
    'p108': 'Minglu LED Street Light 500-1000W',
    'p109': 'Minglu LED Street Light Shoebox 50-100W',
    'p110': 'Minglu LED Street Light Energy Saving',
    'p112': 'Minglu LED Street Light Modular IP65 60-100W',
    'p113': 'Minglu LED Street Light 14000LM',
}

# ---------- products-data.js ----------
js = open('assets/js/products-data.js', encoding='utf-8').read()
for pid, name in NAMES.items():
    i = js.find('{id:"%s"' % pid)
    j = js.find('{id:"', i + 5)
    seg = js[i:j]
    a = seg.find('name:"') + len('name:"')
    b = seg.find('"', a)
    print('JS %-5s %-32s -> %s' % (pid, seg[a:b], name))
    seg = seg[:a] + name + seg[b:]
    js = js[:i] + seg + js[j:]
open('assets/js/products-data.js', 'w', encoding='utf-8', newline='').write(js)

# ---------- category page ----------
p = 'category/led-street-light.html'
s = open(p, encoding='utf-8').read()
OLD = 'Minglu LED Street Light'
OLD_ENC = 'Minglu%20LED%20Street%20Light'

for pid, name in NAMES.items():
    i = s.index('<a href="../product/%s.html" class="product-card-img"' % pid)
    start = s.rindex('<div class="product-card">', 0, i)
    nxt = s.find('<div class="product-card">', i)
    end = nxt if nxt > 0 else s.index('<div style="text-align:center;margin-top', start)
    blk = s[start:end]
    blk = blk.replace(OLD_ENC, name.replace(' ', '%20'))
    blk = blk.replace(OLD, name)
    s = s[:start] + blk + s[end:]

# JSON-LD：按 url 定位，替换同一对象里的 name
for pid, name in NAMES.items():
    pat = re.compile(r'("name": ")([^"]*)(",\s*\n\s*"description": "[^"]*",\s*\n\s*"image": "[^"]*",\s*\n\s*"url": "https://minglulighting\.com/product/%s\.html")' % pid)
    s, k = pat.subn(lambda m: m.group(1) + name + m.group(3), s, count=1)
    if k == 0:
        print('!! JSON-LD 未命中', pid)

open(p, 'w', encoding='utf-8', newline='').write(s)

for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
    json.loads(blk)
print('JSON-LD 解析 OK | div', len(re.findall(r'<div\b', s)), '/', s.count('</div>'))

# 复核
for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
    if 'ItemList' in blk:
        d = json.loads(blk)
        for it in d['mainEntity']['itemListElement']:
            print('  JSON', it['url'].split('/')[-1], '|', it['name'])
print('卡片标题:')
for pid, name in NAMES.items():
    m = re.search(r'product/p%s\.html" class="product-card-title"[^>]*>([^<]*)' % pid, s)
    print('  ', pid, '|', m.group(1) if m else '?')
