import json
import re

P = 'category/solar-light-tower.html'
s = open(P, encoding='utf-8').read()

NAME154 = 'XY-350 Solar light tower'
DESC154 = ('Minglu Lighting XY-350 solar light tower: four 150W LED heads at 160 lm/W on a 6 m telescopic mast, '
           'four 500W monocrystalline panels and a 24V/16kWh LiFePO4 battery in a towable trailer. Illuminates '
           '1,500-2,000 m2 with zero fuel and zero cabling.')
SHORT154 = ('Minglu Lighting XY-350 solar light tower: 4x150W LED heads at 160 lm/W, 4x500W mono panels, '
            '24V/16kWh LiFePO4 battery, 6m telescopic mast, towable trailer')

# ---------- 1. JSON-LD ----------
a = s.index('<script type="application/ld+json">') + len('<script type="application/ld+json">')
b = s.index('</script>', a)
raw = s[a:b]
d = json.loads(raw)
items = d['mainEntity']['itemListElement']
# 更新 p98 图片
for it in items:
    if it['url'].endswith('/p98.html'):
        it['image'] = 'assets/images/products/Tower/lb/1.jpg'
base = [it for it in items if it['url'].endswith('/p98.html')][0]
new = json.loads(json.dumps(base))
new['name'] = NAME154
new['description'] = DESC154
new['image'] = 'assets/images/products/Tower/lb/2.jpg'
new['url'] = 'https://minglulighting.com/product/p154.html'
if 'offers' in new and isinstance(new['offers'], dict):
    new['offers']['url'] = 'https://minglulighting.com/product/p154.html'
items.append(new)
d['mainEntity']['numberOfItems'] = len(items)
s = s[:a] + '\n' + json.dumps(d, ensure_ascii=False, indent=2) + '\n    ' + s[b:]

# ---------- 2. p98 卡片图 ----------
s = s.replace('<img src="../assets/images/all-products/1764299674852868410422288384.webp" alt="Solar light tower"',
              '<img src="../assets/images/products/Tower/lb/1.jpg" alt="Solar light tower"')

# ---------- 3. 追加 p154 卡片 ----------
cstart = s.index('<div class="product-card">')
cend = s.index('</div>\n                </div>', cstart) + len('</div>\n                </div>')
card = s[cstart:cend]
card = card.replace('p98.html', 'p154.html')
card = card.replace('../assets/images/products/Tower/lb/1.jpg', '../assets/images/products/Tower/lb/2.jpg')
card = card.replace('alt="Solar light tower"', 'alt="%s"' % NAME154)
card = card.replace('class="product-card-title" target="_blank">Solar light tower</a>',
                    'class="product-card-title" target="_blank">%s</a>' % NAME154)
card = re.sub(r'(<div class="product-card-overlay"><p>).*?(</p></div>)',
              lambda m: m.group(1) + SHORT154 + m.group(2), card, count=1, flags=re.S)
card = re.sub(r'(for%3A%20)[^"]*(")', lambda m: m.group(1) + 'XY-350%20Solar%20light%20tower' + m.group(2), card, count=1)
s = s[:cend] + card + s[cend:]

open(P, 'w', encoding='utf-8', newline='').write(s)

# 校验
s2 = open(P, encoding='utf-8').read()
blk = re.search(r'<script type="application/ld\+json">(.*?)</script>', s2, re.S).group(1)
dd = json.loads(blk)
print('JSON OK, numberOfItems =', dd['mainEntity']['numberOfItems'])
print('卡片数 =', s2.count('class="product-card"'))
print('p154 引用 =', s2.count('p154.html'))
