import json
import os
import re

CATS = [
    ("solar-street-light", "Solar Street Light"),
    ("solar-garden-light", "Solar Garden Light"),
    ("solar-lawn-light", "Solar Lawn Light"),
    ("solar-pillar-light", "Solar Pillar Light"),
    ("solar-wall-light", "Solar Wall Light"),
    ("solar-strip-light", "Solar Strip Light"),
    ("solar-table-chair", "Solar Table & Chair"),
    ("solar-flood-light", "Solar Flood Light"),
    ("solar-light-tower", "Solar Light Tower"),
    ("led-street-light", "LED Street Light"),
    ("led-flood-light", "LED Flood Light"),
    ("led-high-bay-light", "LED High Bay Light"),
]

changed = []
for slug, name in CATS:
    p = 'category/%s.html' % slug
    s = open(p, encoding='utf-8').read()

    pills = ['<a href="../products.html" class="filter-btn">All Products</a>']
    for cs, cn in CATS:
        act = ' active' if cs == slug else ''
        pills.append('<a href="%s.html" class="filter-btn%s">%s</a>' % (cs, act, cn))
    new_bar = '<div class="filter-bar" id="catFilterBar">\n            ' + '\n            '.join(pills) + '\n        </div>'

    s, k = re.subn(r'<div class="category-filter-bar">.*?</div>', new_bar, s, count=1, flags=re.S)
    if k != 1:
        print('!! filter bar miss', p)
        continue

    # 移动端下拉：加 All Products，去掉括号计数
    m = re.search(r'<select class="category-select"([^>]*)>(.*?)</select>', s, re.S)
    if m:
        opts = ['<option value="../products.html">All Products</option>']
        for cs, cn in CATS:
            sel = ' selected' if cs == slug else ''
            opts.append('<option value="%s.html"%s>%s</option>' % (cs, sel, cn))
        new_sel = '<select class="category-select"%s>%s</select>' % (m.group(1), ''.join(opts))
        s = s[:m.start()] + new_sel + s[m.end():]
    else:
        print('!! select miss', p)

    open(p, 'w', encoding='utf-8', newline='').write(s)
    changed.append(p)

print('改写分类页:', len(changed))
