import json, re, glob, os
from collections import Counter

cats = json.load(open('tmp/cat_orders.json', encoding='utf-8'))


def norm_name(n):
    s = n.lower()
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    return ' '.join(s.split())


def img_key(img):
    return img  # full path


def model_key(name):
    """Extract model/spec token for 'same series' detection."""
    n = name.lower()
    m = re.search(r'\(([^)]+)\)', n)  # (SG-2)
    if m:
        return 'model:' + re.sub(r'[^a-z0-9]', '', m.group(1))
    m = re.search(r'\b(sll|spl|sg|tr|lfl|m)\s*-?\s*(\d+[a-z]?)\b', n)
    if m:
        return 'model:' + m.group(1) + re.sub(r'[^a-z0-9]', '', m.group(2))
    return None


def adjacency_flags(ids, products):
    """Flag adjacent pairs (linear + 3-col grid vertical) that look duplicated."""
    flags = []
    for i in range(len(ids) - 1):
        a, b = products[ids[i]], products[ids[i + 1]]
        reasons = []
        if norm_name(a['name']) == norm_name(b['name']):
            reasons.append('同名')
        if img_key(a['image']) == img_key(b['image']):
            reasons.append('同图')
        mk_a, mk_b = model_key(a['name']), model_key(b['name'])
        if mk_a and mk_a == mk_b:
            reasons.append('同型号')
        if reasons:
            flags.append((i + 1, ids[i], ids[i + 1], '+'.join(reasons)))
    # 3-column vertical adjacency
    for i in range(len(ids) - 3):
        a, b = products[ids[i]], products[ids[i + 3]]
        reasons = []
        if norm_name(a['name']) == norm_name(b['name']):
            reasons.append('同名')
        if img_key(a['image']) == img_key(b['image']):
            reasons.append('同图')
        mk_a, mk_b = model_key(a['name']), model_key(b['name'])
        if mk_a and mk_a == mk_b:
            reasons.append('同型号')
        if reasons:
            flags.append((i + 1, ids[i], ids[i + 3], '纵向' + '+'.join(reasons)))
    return flags


print('=== 各分类入口一致性 & 相邻相似检查 ===')
summary = []
for c in cats:
    slug = c['slug']
    products = {p['id']: p for p in c['ids']}
    data_order = [p['id'] for p in c['ids']]
    f = 'category/%s.html' % slug
    card_order, json_order = [], []
    if os.path.exists(f):
        s = open(f, encoding='utf-8').read()
        card_order = [m.group(1) for m in re.finditer(r'<a href="\.\./product/([A-Za-z0-9-]+)\.html" class="product-card-img"', s)]
        for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', s):
            try:
                d = json.loads(m.group(1))
            except Exception:
                continue
            if d.get('mainEntity'):
                json_order = [x['url'].split('/')[-1].replace('.html', '') for x in d['mainEntity']['itemListElement']]
                break
    consistent = (data_order == card_order == json_order)
    flags = adjacency_flags(data_order, products)
    # 首行前三是否相似
    head_flags = adjacency_flags(data_order[:3], products)
    summary.append((slug, len(data_order), consistent, len(flags), len(head_flags)))
    print('\n%-22s data=%d card=%d json=%d 一致=%s 相邻相似=%d 首行相似=%d' % (
        slug, len(data_order), len(card_order), len(json_order), consistent, len(flags), len(head_flags)))
    if not consistent:
        print('   data:', ' '.join(data_order))
        print('   card:', ' '.join(card_order))
        print('   json:', ' '.join(json_order))
    if flags:
        for pos, a, b, why in flags:
            print('   [%2d] %s(%s) <> %s(%s) : %s' % (
                pos, a, products[a]['name'][:32], b, products[b]['name'][:32], why))

print('\n=== 汇总 ===')
print('分类数', len(summary), '| 不一致入口', sum(1 for x in summary if not x[2]),
      '| 有相邻相似', sum(1 for x in summary if x[3]),
      '| 首行相似', sum(1 for x in summary if x[4]))
