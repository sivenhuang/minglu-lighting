import re, json

ORDER = json.load(open('tmp/street_order.json', encoding='utf-8'))
SLUG = 'solar-street-light'
PD = 'assets/js/products-data.js'
CAT = 'category/solar-street-light.html'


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


def card_blocks(s, grid, gclose):
    out = []
    for m in re.finditer(r'<div class="product-card">', s[grid:gclose]):
        st = grid + m.start()
        nxt = s.find('<div class="product-card">', st + 20, gclose)
        out.append((st, nxt if nxt > 0 else find_div_close(s, st)))
    return out


def json_entries(body):
    starts = [m.start() for m in re.finditer(r'\{\s*"@type": "Product",', body)]
    out = []
    for st in starts:
        depth, instr, esc, end = 0, False, False, None
        for j in range(st, len(body)):
            c = body[j]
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
        out.append((st, end))
    return out


# ---- category page ----
c = open(CAT, encoding='utf-8').read()
tm = [m for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', c) if 'mainEntity' in m.group(1)][0]
body = tm.group(1)
ents = json_entries(body)
eids = [re.search(r'product/([A-Za-z0-9-]+)\.html', body[a:b]).group(1) for a, b in ents]
assert set(eids) == set(ORDER) and len(eids) == len(ORDER)
by_id = {pid: body[a:b] for pid, (a, b) in zip(eids, ents)}
sep = body[ents[0][1]:ents[1][0]]
arr_close = body.find(']', ents[-1][1])
new_body = body[:ents[0][0]] + sep.join(by_id[p] for p in ORDER) + body[arr_close:]
c = c[:tm.start(1)] + new_body + c[tm.end(1):]

grid = c.find('<div class="category-grid"')
gclose = find_div_close(c, grid)
cbs = card_blocks(c, grid, gclose)
cids = [re.search(r'\.\./product/([A-Za-z0-9-]+)\.html', c[a:b]).group(1) for a, b in cbs]
assert set(cids) == set(ORDER) and len(cids) == len(ORDER)
by_id_c = {pid: c[a:b] for pid, (a, b) in zip(cids, cbs)}
sep_c = c[cbs[0][1]:cbs[1][0]]
new_cards = sep_c.join(by_id_c[p] for p in ORDER)
c = c[:cbs[0][0]] + new_cards + c[cbs[-1][1]:]
assert len(re.findall(r'<div\b', c)) == c.count('</div>')
d = [json.loads(m.group(1)) for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', c) if 'mainEntity' in m.group(1)][0]
jids = [x['url'].split('/')[-1].replace('.html', '') for x in d['mainEntity']['itemListElement']]
final_cards = [m.group(1) for m in re.finditer(r'<a href="\.\./product/([A-Za-z0-9-]+)\.html" class="product-card-img"', c)]
assert jids == ORDER and final_cards == ORDER
open(CAT, 'w', encoding='utf-8', newline='\n').write(c)
print('category OK:', ' '.join(jids))

# ---- products-data.js ----
s = open(PD, encoding='utf-8').read()
starts = [m.start() for m in re.finditer(r'\{id:"[A-Za-z0-9-]+"', s)]
segs = [(starts[i], starts[i + 1] if i + 1 < len(starts) else len(s)) for i in range(len(starts))]
ids = [re.match(r'\{id:"([A-Za-z0-9-]+)"', s[a:b]).group(1) for a, b in segs]
slots = [i for i, pid in enumerate(ids) if 'categorySlug:"%s"' % SLUG in s[segs[i][0]:segs[i][1]]]
assert len(slots) == len(ORDER)
by_slot = {ids[i]: s[segs[i][0]:segs[i][1]] for i in slots}
repls = [(i, by_slot[pid]) for i, pid in zip(slots, ORDER)]
for i, text in sorted(repls, reverse=True):
    a, b = segs[i]
    s = s[:a] + text + s[b:]
open(PD, 'w', encoding='utf-8', newline='\n').write(s)

s2 = open(PD, encoding='utf-8').read()
st2 = [m.start() for m in re.finditer(r'\{id:"[A-Za-z0-9-]+"', s2)]
got = []
for i, st in enumerate(st2):
    en = st2[i + 1] if i + 1 < len(st2) else len(s2)
    seg = s2[st:en]
    pid = re.match(r'\{id:"([A-Za-z0-9-]+)"', seg).group(1)
    if 'categorySlug:"%s"' % SLUG in seg:
        got.append(pid)
assert got == ORDER, got
print('data OK:', ' '.join(got))
