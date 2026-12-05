import re

PD = 'assets/js/products-data.js'
ORDERS = {
    'solar-street-light': 'p5 p54 p134 p13 p20 DB-820 p15 p9 p8 p23 p3 p2 p138 p140 p137 p47 p35 p45 p135 p139 p148 p22 p1 p11 p136 p26 p30'.split(),
    'solar-pillar-light': 'p91 p94 p90 p89 p86 p93 p87 p88 p92'.split(),
    'solar-strip-light': 'p96 p147 p95'.split(),
    'solar-flood-light': 'p58 p97'.split(),
    'led-street-light': 'p110 p113 p105 p107 p106 p112 p108 p109'.split(),
    'led-flood-light': 'p120 p118 p117 p128 p125 p144 p126 p123 p127 p114 p122 p119'.split(),
}

s = open(PD, encoding='utf-8').read()
starts = [m.start() for m in re.finditer(r'\{id:"[A-Za-z0-9-]+"', s)]
segs = [(starts[i], starts[i + 1] if i + 1 < len(starts) else len(s)) for i in range(len(starts))]
ids = [re.match(r'\{id:"([A-Za-z0-9-]+)"', s[a:b]).group(1) for a, b in segs]
cat_of = {}
for pid, (a, b) in zip(ids, segs):
    m = re.search(r'categorySlug:"([^"]+)"', s[a:b])
    if m:
        cat_of[pid] = m.group(1)

# Build ONE global replacement list: (slot_index, object_text), from all categories
replacements = []
for slug, target in ORDERS.items():
    slots = [i for i, pid in enumerate(ids) if cat_of.get(pid) == slug]
    cur = [ids[i] for i in slots]
    assert len(slots) == len(target) and set(cur) == set(target), (slug, cur, target)
    by_id = {ids[i]: s[segs[i][0]:segs[i][1]] for i in slots}
    for i, pid in zip(slots, target):
        replacements.append((i, by_id[pid]))

# Apply all replacements once, from BACK to FRONT (offsets stay valid)
for i, text in sorted(replacements, key=lambda x: x[0], reverse=True):
    a, b = segs[i]
    s = s[:a] + text + s[b:]

open(PD, 'w', encoding='utf-8', newline='\n').write(s)

# verify
s2 = open(PD, encoding='utf-8').read()
st2 = [m.start() for m in re.finditer(r'\{id:"[A-Za-z0-9-]+"', s2)]
seg2 = [(st2[i], st2[i + 1] if i + 1 < len(st2) else len(s2)) for i in range(len(st2))]
got = {}
all_ids = []
for a, b in seg2:
    seg = s2[a:b]
    pid = re.match(r'\{id:"([A-Za-z0-9-]+)"', seg).group(1)
    all_ids.append(pid)
    m = re.search(r'categorySlug:"([^"]+)"', seg)
    if m:
        got.setdefault(m.group(1), []).append(pid)
for slug, target in ORDERS.items():
    assert got[slug] == target, (slug, got[slug], target)
assert len(all_ids) == 96 and len(set(all_ids)) == 96
print('all verified, products', len(all_ids))
