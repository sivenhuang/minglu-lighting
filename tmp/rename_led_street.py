import re, json

NEWNAME = 'Minglu LED Street Light'
PIDS = ['p107', 'p105', 'p106', 'p108', 'p109', 'p110', 'p112', 'p113']

# ---------- products-data.js ----------
js = open('assets/js/products-data.js', encoding='utf-8').read()
cnt = 0
for pid in PIDS:
    i = js.find('{id:"%s"' % pid)
    j = js.find('{id:"', i + 5)
    seg = js[i:j]
    a = seg.find('name:"') + len('name:"')
    b = seg.find('"', a)
    print('JS %s: %s -> %s' % (pid, seg[a:b][:40], NEWNAME))
    seg = seg[:a] + NEWNAME + seg[b:]
    js = js[:i] + seg + js[j:]
    cnt += 1
open('assets/js/products-data.js', 'w', encoding='utf-8', newline='').write(js)
print('products-data.js 更新', cnt, '个')

# ---------- category/led-street-light.html ----------
p = 'category/led-street-light.html'
s = open(p, encoding='utf-8').read()

for pid in PIDS:
    # 卡片块边界
    i = s.index('<a href="../product/%s.html" class="product-card-img"' % pid)
    start = s.rindex('<div class="product-card">', 0, i)
    nxt = s.find('<div class="product-card">', i)
    end = nxt if nxt > 0 else s.index('<div style="text-align:center;margin-top', start)
    blk = s[start:end]

    # alt
    blk = re.sub(r'alt="[^"]*"', 'alt="%s"' % NEWNAME, blk, count=1)
    # 标题文字
    blk = re.sub(r'(class="product-card-title"[^>]*>).*?(</a>)',
                 lambda m: m.group(1) + NEWNAME + m.group(2), blk, count=1, flags=re.S)
    # WhatsApp 预填
    blk = re.sub(r'(for%3A%20)[^"]*', lambda m: m.group(1) + NEWNAME.replace(' ', '%20'), blk, count=1)

    s = s[:start] + blk + s[end:]

# JSON-LD：name（顺带修 p107/p105 的页脚垃圾描述）
overlay = {}
for pid in PIDS:
    m = re.search(r'href="\.\./product/%s\.html" class="product-card-img"[\s\S]{0,900}?product-card-overlay"><p>(.*?)</p>' % pid, s)
    overlay[pid] = m.group(1) if m else ''

for pid in PIDS:
    pat = re.compile(
        r'("name": ")([^"]*)(",\s*\n\s*"description": ")([^"]*)(",\s*\n\s*"image": "[^"]*",\s*\n\s*"url": "https://minglulighting\.com/product/%s\.html")' % pid)
    def repl(m):
        desc = m.group(4)
        if 'Subscribe to get the latest' in desc or 'Copyright 2026' in desc:
            desc = overlay.get(pid) or ('Minglu Lighting %s: LED street light engineered for urban roads and parking areas.' % NEWNAME)
        return m.group(1) + NEWNAME + m.group(3) + desc + m.group(5)
    s, k = pat.subn(repl, s, count=1)
    if k == 0:
        print('!! JSON-LD 未命中', pid)

open(p, 'w', encoding='utf-8', newline='').write(s)

# 校验
for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
    json.loads(blk)
print('JSON-LD 解析 OK | div', len(re.findall(r'<div\b', s)), '/', s.count('</div>'))
print('卡片标题数:', len(re.findall(r'class="product-card-title"[^>]*>' + re.escape(NEWNAME), s)))
print('残留旧名（卡片区外可能仍有）:', s.count('outdoor led street lamp lantern'))
