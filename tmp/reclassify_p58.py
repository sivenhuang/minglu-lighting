# -*- coding: utf-8 -*-
"""把 p58 从 Solar Garden Light 归类到 Solar Flood Light，并改卡片描述。"""
import re

NEW_DESC = 'Minglu Lighting Solar flood light: TX-36/TX-48'

# ---------- 1) products-data.js ----------
P = 'assets/js/products-data.js'
js = open(P, encoding='utf-8').read()
i = js.find('{id:"p58"')
depth = 0; j = i
while j < len(js):
    if js[j] == '{': depth += 1
    elif js[j] == '}':
        depth -= 1
        if depth == 0: break
    j += 1
obj = js[i:j+1]
new_obj = obj.replace('category:"Solar Garden Light"', 'category:"Solar Flood Light"')
new_obj = new_obj.replace('categorySlug:"solar-garden-light"', 'categorySlug:"solar-flood-light"')
new_obj = re.sub(r'(description:")[^"]*(")', lambda m: m.group(1) + NEW_DESC + m.group(2), new_obj, count=1)
js = js[:i] + new_obj + js[j+1:]
open(P, 'w', encoding='utf-8').write(js)
print('=== products-data.js p58 对象已改 ===')
print('  category:', 'Solar Flood Light' in new_obj)
print('  categorySlug:', 'solar-flood-light' in new_obj)
print('  description:', NEW_DESC in new_obj)

# ---------- 2) product/p58.html ----------
P2 = 'product/p58.html'
s = open(P2, encoding='utf-8').read()
# 2a) JSON-LD category 属性
s = s.replace('"category": "Solar Garden Light"', '"category": "Solar Flood Light"', 1)
# 2b) JSON-LD 面包屑第3项
s = s.replace('"name": "Solar Garden Light",\n      "item": "https://minglulighting.com/category/solar-garden-light.html"',
              '"name": "Solar Flood Light",\n      "item": "https://minglulighting.com/category/solar-flood-light.html"', 1)
# 2c) page-hero 副标题
s = s.replace('<p>Solar Garden Light - Professional grade solar &amp; LED lighting solution</p>',
              '<p>Solar Flood Light - Professional grade solar &amp; LED lighting solution</p>', 1)
# 2d) 面包屑导航链接（只有一条 ../category/solar-garden-light.html）
s = s.replace('<a href="../category/solar-garden-light.html">Solar Garden Light</a>',
              '<a href="../category/solar-flood-light.html">Solar Flood Light</a>', 1)
open(P2, 'w', encoding='utf-8').write(s)
print('\n=== product/p58.html 已改 ===')
for kw in ['"category": "Solar Flood Light"', 'category/solar-flood-light.html', 'Solar Flood Light - Professional']:
    print('  %s: %d' % (kw[:40], s.count(kw)))
# 相关产品卡片标签应保留
print('  相关卡片 Solar Garden Light 保留数:', s.count('<p>Solar Garden Light</p>'))
