import json, re

D = json.load(open('tmp/all_cat_products.json', encoding='utf-8'))


def norm_name(n):
    s = n.lower()
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    return ' '.join(s.split())


def model_key(name):
    n = name.lower()
    m = re.search(r'\(([^)]+)\)', n)
    if m:
        k = re.sub(r'[^a-z0-9]', '', m.group(1))
        return 'model:' + k
    return None


def conflict(a, b):
    reasons = []
    if norm_name(a['name']) == norm_name(b['name']):
        reasons.append('同名')
    if a['image'] == b['image']:
        reasons.append('同图')
    ma, mb = model_key(a['name']), model_key(b['name'])
    if ma and ma == mb:
        reasons.append('同型号')
    return reasons


def check(order, prods):
    """Return list of conflicting adjacent pairs (linear + 3-col vertical)."""
    bad = []
    for i in range(len(order) - 1):
        r = conflict(prods[order[i]], prods[order[i + 1]])
        if r:
            bad.append(('横', i + 1, order[i], order[i + 1], '+'.join(r)))
    for i in range(len(order) - 3):
        r = conflict(prods[order[i]], prods[order[i + 3]])
        if r:
            bad.append(('纵', i + 1, order[i], order[i + 3], '+'.join(r)))
    return bad


def greedy_order(ids, prods, seed=0):
    """Greedy: at each step pick candidate with fewest conflicts against prev-1 and prev-3."""
    import random
    random.seed(seed)
    remaining = list(ids)
    order = []
    while remaining:
        scored = []
        for cand in remaining:
            score = 0
            if order:
                score += len(conflict(prods[order[-1]], prods[cand])) * 10
            if len(order) >= 3:
                score += len(conflict(prods[order[-3]], prods[cand])) * 10
            # prefer spacing from same-model products already placed (further back better)
            for j, placed in enumerate(order):
                r = conflict(prods[placed], prods[cand])
                if r:
                    score += max(0, 4 - (len(order) - j))
            scored.append((score, random.random(), cand))
        scored.sort()
        order.append(scored[0][2])
        remaining.remove(scored[0][2])
    return order


TARGETS = {
    'solar-street-light': None,
    'solar-pillar-light': None,
    'solar-strip-light': None,
    'led-street-light': None,
    'led-flood-light': None,
}

result = {}
for slug in TARGETS:
    prods = {p['id']: p for p in D[slug]}
    ids = [p['id'] for p in D[slug]]
    best = None
    for seed in range(300):
        cand = greedy_order(ids, prods, seed)
        bad = check(cand, prods)
        # secondary objective: same-model pairs should be far apart
        spread = 0
        for i in range(len(cand)):
            for j in range(i + 1, len(cand)):
                if conflict(prods[cand[i]], prods[cand[j]]):
                    spread += (j - i)
        key = (len(bad), -spread)
        if best is None or key < best[0]:
            best = (key, cand, bad)
    _, order, bad = best
    result[slug] = order
    print('\n===', slug, 'conflicts', len(bad))
    print(' ', ' '.join(order))
    for b in bad:
        print('   BAD', b)

json.dump(result, open('tmp/designed_orders.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('\nsaved tmp/designed_orders.json')
