import re, json

PD = 'assets/js/products-data.js'
CAT = 'category/solar-garden-light.html'
TARGET = 'solar-garden-light'
NEW_ORDER = ['p78', 'p63', 'p141', 'p84', 'p56', 'p79', 'p75', 'p77',
             'p57', 'p153', 'p152', 'p80', 'p61', 'p82']
assert len(NEW_ORDER) == 14 and len(set(NEW_ORDER)) == 14

# ============ 1. products-data.js ============
s = open(PD, encoding='utf-8').read()
arr_start = s.find('PRODUCTS=[')
obj_start = s.find('{id:"', arr_start)
arr_end = s.find('];', obj_start)
starts = [obj_start + m.start() for m in re.finditer(r'\{id:"[A-Za-z0-9-]+"', s[obj_start:arr_end])]
assert len(starts) == 96, len(starts)
# each object spans from its start to the next start (exclusive); last ends at arr_end
segs = [(starts[i], starts[i + 1] if i + 1 < len(starts) else arr_end) for i in range(len(starts))]
ids = [re.match(r'\{id:"([A-Za-z0-9-]+)"', s[a:b]).group(1) for a, b in segs]
slot_idx = [i for i, pid in enumerate(ids) if 'categorySlug:"%s"' % TARGET in s[segs[i][0]:segs[i][1]]]
assert len(slot_idx) == 14, slot_idx
assert set(ids[i] for i in slot_idx) == set(NEW_ORDER)

by_id = {ids[i]: s[segs[i][0]:segs[i][1]] for i in slot_idx}
new_by_slot = {ids[i]: by_id[pid] for i, pid in zip(slot_idx, NEW_ORDER)}
for i in sorted(slot_idx, reverse=True):
    a, b = segs[i]
    s = s[:a] + new_by_slot[ids[i]] + s[b:]
open(PD, 'w', encoding='utf-8', newline='\n').write(s)

s2 = open(PD, encoding='utf-8').read()
st2 = [m.start() for m in re.finditer(r'\{id:"[A-Za-z0-9-]+"', s2)]
garden2 = []
for i, st in enumerate(st2):
    en = st2[i + 1] if i + 1 < len(st2) else len(s2)
    seg = s2[st:en]
    pid = re.match(r'\{id:"([A-Za-z0-9-]+)"', seg).group(1)
    cs = re.search(r'categorySlug:"([^"]+)"', seg)
    if cs and cs.group(1) == TARGET:
        garden2.append(pid)
assert garden2 == NEW_ORDER, garden2
print('data order:', ' '.join(garden2))

# ============ 2. category page ============
c = open(CAT, encoding='utf-8').read()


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


# --- 2a. JSON-LD itemListElement ---
target_m = None
for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', c):
    if 'mainEntity' in m.group(1):
        target_m = m
        break
assert target_m
body = target_m.group(1)
lb = body.find('"itemListElement"')
assert lb > 0
entry_starts = [m.start() for m in re.finditer(r'\{\s*"@type": "Product",', body[lb:])]
entry_starts = [lb + x for x in entry_starts]
assert len(entry_starts) == 14, len(entry_starts)
# entry end = just before next entry's leading brace, considering the comma separator
# find ']' that closes array (first ']' after last entry start)
def find_obj_end(text, start):
    depth, instr, esc = 0, False, False
    for j in range(start, len(text)):
        ch = text[j]
        if instr:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                instr = False
        else:
            if ch == '"':
                instr = True
            elif ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    return j + 1
    raise RuntimeError('unbalanced')

entries = []
for st in entry_starts:
    en = find_obj_end(body, st)
    entries.append((st, en))
ids_j = [re.search(r'product/(p\d+)\.html', body[a:b]).group(1) for a, b in entries]
assert set(ids_j) == set(NEW_ORDER), ids_j
by_id_j = {pid: body[a:b] for pid, (a, b) in zip(ids_j, entries)}
sep = body[entries[0][1]:entries[1][0]]
assert sep.strip() == ',', repr(sep)
arr_close = body.find(']', entries[-1][1])
new_arr = sep.join(by_id_j[p] for p in NEW_ORDER)
new_body = body[:entries[0][0]] + new_arr + body[arr_close:]
c = c[:target_m.start(1)] + new_body + c[target_m.end(1):]

# --- 2b. cards (recompute offsets) ---
grid = c.find('<div class="category-grid"')
assert grid > 0
gclose = find_div_close(c, grid)
card_starts = [m.start() for m in re.finditer(r'<div class="product-card">', c[grid:gclose])]
card_starts = [grid + x for x in card_starts]
assert len(card_starts) == 14, len(card_starts)
card_blocks = []
for st in card_starts:
    nxt = c.find('<div class="product-card">', st + 20, gclose)
    en = nxt if nxt > 0 else find_div_close(c, st)
    card_blocks.append((st, en))
ids_c = [re.search(r'\.\./product/(p\d+)\.html', c[a:b]).group(1) for a, b in card_blocks]
assert set(ids_c) == set(NEW_ORDER), ids_c
by_id_c = {pid: c[a:b] for pid, (a, b) in zip(ids_c, card_blocks)}
sep_c = c[card_blocks[0][1]:card_blocks[1][0]]
assert sep_c.strip() == '', repr(sep_c[:40])
new_cards = sep_c.join(by_id_c[p] for p in NEW_ORDER)
c = c[:card_blocks[0][0]] + new_cards + c[card_blocks[-1][1]:]
open(CAT, 'w', encoding='utf-8', newline='\n').write(c)

# ============ 3. validate ============
d = None
for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', c):
    j = json.loads(m.group(1))
    if j.get('mainEntity'):
        d = j
assert d
json_ids = [x['url'].split('/')[-1].replace('.html', '') for x in d['mainEntity']['itemListElement']]
card_ids = [m.group(1) for m in re.finditer(r'<a href="\.\./product/(p\d+)\.html" class="product-card-img"', c)]
assert json_ids == NEW_ORDER, json_ids
assert card_ids == NEW_ORDER, card_ids
assert d['mainEntity']['numberOfItems'] == 14
assert len(re.findall(r'<div\b', c)) == c.count('</div>'), 'div imbalance'
print('category json:', ' '.join(json_ids))
print('category card:', ' '.join(card_ids))
print('ALL OK')
