import re, json, random

SLUG = 'solar-street-light'
FIXED = ['p134', 'p137', 'p135', 'p22', 'p9', 'p2']
PD = 'assets/js/products-data.js'
CAT = 'category/solar-street-light.html'

D = json.load(open('tmp/all_cat_products.json', encoding='utf-8'))
P = {p['id']: p for p in D[SLUG]}
ALL = [p['id'] for p in D[SLUG]]
assert set(FIXED) <= set(ALL) and len(FIXED) == 6
REST = [x for x in ALL if x not in FIXED]


def nm(pid):
    s = P[pid]['name'].lower()
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', s).split())


def model(pid):
    m = re.search(r'\(([^)]+)\)', P[pid]['name'].lower())
    return 'model:' + re.sub(r'[^a-z0-9]', '', m.group(1)) if m else None


def conflict(a, b):
    reasons = []
    if nm(a) == nm(b):
        reasons.append('同名')
    if P[a]['image'] == P[b]['image']:
        reasons.append('同图')
    ma, mb = model(a), model(b)
    if ma and ma == mb:
        reasons.append('同型号')
    return reasons


def check(order):
    bad = []
    for i in range(len(order) - 1):
        r = conflict(order[i], order[i + 1])
        if r:
            bad.append(('横', order[i], order[i + 1], r))
    for i in range(len(order) - 3):
        r = conflict(order[i], order[i + 3])
        if r:
            bad.append(('纵', order[i], order[i + 3], r))
    return bad


# greedy randomize REST, checking against last-1 and last-3 (respect fixed prefix)
best = None
for seed in range(500):
    random.seed(seed)
    remaining = list(REST)
    order = list(FIXED)
    while remaining:
        scored = []
        for cand in remaining:
            score = len(conflict(order[-1], cand)) * 10 if order else 0
            if len(order) >= 3:
                score += len(conflict(order[-3], cand)) * 10
            for j, placed in enumerate(order):
                if conflict(placed, cand):
                    score += max(0, 4 - (len(order) - j))
            scored.append((score, random.random(), cand))
        scored.sort()
        pick = scored[0][2]
        order.append(pick)
        remaining.remove(pick)
    bad = check(order)
    spread = sum((j - i) for i in range(len(order)) for j in range(i + 1, len(order)) if conflict(order[i], order[j]))
    key = (len(bad), -spread)
    if best is None or key < best[0]:
        best = (key, order, bad)

_, ORDER, bad = best
assert ORDER[:6] == FIXED
print('conflicts', len(bad), 'order:', ' '.join(ORDER))
for b in bad:
    print(' BAD', b)
json.dump(ORDER, open('tmp/street_order.json', 'w', encoding='utf-8'))
