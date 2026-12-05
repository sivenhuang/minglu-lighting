import re, json

IDS = ['p56', 'p57', 'p61', 'p63', 'p75']
OLD_NAME = 'Solar Yard Light'
NEW_NAME = 'Solar Garden/Lawn Lights'
YARD = 'category/solar-yard-light.html'
GARDEN = 'category/solar-garden-light.html'


def product_blocks(text):
    blocks, idx = [], 0
    while True:
        m = re.search(r'\{\s*"@type": "Product",', text[idx:])
        if not m:
            break
        start = idx + m.start()
        depth, instr, esc, end = 0, False, False, None
        for j in range(start, len(text)):
            c = text[j]
            if instr:
                if esc:
                    esc = False
                elif c == '\\':
                    esc = True
                elif c == '"':
                    instr = False
            else:
                if c == '"':
                    instr = True
                elif c == '{':
                    depth += 1
                elif c == '}':
                    depth -= 1
                    if depth == 0:
                        end = j + 1
                        break
        if end is None:
            raise RuntimeError('unbalanced JSON object')
        blocks.append((start, end))
        idx = end
    return blocks


def ld_target(s):
    for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', s):
        if 'mainEntity' in m.group(1) and 'itemListElement' in m.group(1):
            return m
    raise RuntimeError('no ItemList script')


def find_div_close(s, open_pos):
    depth = 0
    for j in range(open_pos, len(s)):
        if s.startswith('<div', j):
            depth += 1
        elif s.startswith('</div>', j):
            depth -= 1
            if depth == 0:
                return j + len('</div>')
    raise RuntimeError('unbalanced div')


def card_blocks(s):
    out = []
    for m in re.finditer(r'<div class="product-card">', s):
        start = m.start()
        nxt = s.find('<div class="product-card">', start + 20)
        end = nxt if nxt > 0 else find_div_close(s, start)
        out.append((start, end))
    return out


y = open(YARD, encoding='utf-8').read()
g = open(GARDEN, encoding='utf-8').read()

# ---- extract from yard (original, unmodified) ----
cards, entries = {}, {}
for a, b in card_blocks(y):
    blk = y[a:b]
    m = re.search(r'\.\./product/(p\d+)\.html', blk)
    if m and m.group(1) in IDS:
        cards[m.group(1)] = blk.rstrip()
assert set(cards) == set(IDS)

ym = ld_target(y)
ybody = ym.group(1)
for a, b in product_blocks(ybody):
    raw = ybody[a:b]
    m = re.search(r'product/(p\d+)\.html', raw)
    if m and m.group(1) in IDS:
        entries[m.group(1)] = raw
assert set(entries) == set(IDS)

# ---- yard: JSON-LD first (offsets still valid), then cards (recompute) ----
for pid in IDS:
    raw = entries[pid]
    pos = ybody.find(raw)
    assert ybody[pos + len(raw)] == ','
    ybody = ybody[:pos] + ybody[pos + len(raw) + 1:]
y = y[:ym.start(1)] + ybody + y[ym.end(1):]
assert '"numberOfItems": 14' in y
y = y.replace('"numberOfItems": 14', '"numberOfItems": 9', 1)
for a, b in sorted(card_blocks(y), reverse=True):
    if any(re.search(r'\.\./product/%s\.html' % pid, y[a:b]) for pid in IDS):
        y = y[:a] + y[b:]
assert all(('product/%s.html' % p) not in y for p in IDS)
open(YARD, 'w', encoding='utf-8', newline='\n').write(y)
print('yard done: cards', len(card_blocks(y)), 'json items',
      len(product_blocks(ld_target(y).group(1))))

# ---- garden: JSON-LD first (offsets still valid), then cards (recompute) ----
gm = ld_target(g)
gbody = gm.group(1)
gblocks = product_blocks(gbody)
last_end = gblocks[-1][1]
gbody = gbody[:last_end] + ''.join(',\n      ' + entries[pid] for pid in IDS) + gbody[last_end:]
g = g[:gm.start(1)] + gbody + g[gm.end(1):]
assert '"numberOfItems": 4' in g
g = g.replace('"numberOfItems": 4', '"numberOfItems": 9', 1)
cb = card_blocks(g)
assert cb, 'no cards'
insert_at = cb[-1][1]
new_cards = ''.join('\n                ' + cards[pid].replace(OLD_NAME, NEW_NAME) + '\n' for pid in IDS)
g = g[:insert_at] + new_cards + g[insert_at:]
open(GARDEN, 'w', encoding='utf-8', newline='\n').write(g)
print('garden done: cards', len(card_blocks(g)), 'json items',
      len(product_blocks(ld_target(g).group(1))))

# ---- structural validation ----
for f in [YARD, GARDEN]:
    s = open(f, encoding='utf-8').read()
    assert len(re.findall(r'<div\b', s)) == s.count('</div>'), (f, 'div')
    d = json.loads(ld_target(s).group(1))
    me = d['mainEntity']
    assert me['numberOfItems'] == len(me['itemListElement']), (f, 'count')
    urls = [x['url'].split('/')[-1].replace('.html', '') for x in me['itemListElement']]
    listed = [m.group(1) for m in re.finditer(r'<a href="\.\./product/(p\d+)\.html" class="product-card-img"', s)]
    assert urls == listed, (f, urls, listed)
    print(f, 'OK', me['numberOfItems'], urls)
