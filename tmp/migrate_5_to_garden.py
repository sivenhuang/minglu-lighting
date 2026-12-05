import re, json, glob, os, html

IDS = ['p56', 'p57', 'p61', 'p63', 'p75']
OLD_NAME = 'Solar Yard Light'
NEW_NAME = 'Solar Garden/Lawn Lights'
YARD = 'category/solar-yard-light.html'
GARDEN = 'category/solar-garden-light.html'
PD = 'assets/js/products-data.js'


def product_blocks(text):
    """Return [(start, end)] of each Product object inside a JSON-LD script body."""
    blocks = []
    idx = 0
    while True:
        m = re.search(r'\{\s*"@type": "Product",', text[idx:])
        if not m:
            break
        start = idx + m.start()
        depth = 0
        instr = esc = False
        end = None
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
                return j
    raise RuntimeError('unbalanced div')


def card_blocks(s):
    out = []
    for m in re.finditer(r'<div class="product-card">', s):
        start = m.start()
        nxt = s.find('<div class="product-card">', start + 20)
        end = nxt if nxt > 0 else find_div_close(s, start) + len('</div>')
        out.append((start, end))
    return out


# ---------- 1. read yard, extract 5 cards + 5 JSON-LD entries ----------
y = open(YARD, encoding='utf-8').read()
g = open(GARDEN, encoding='utf-8').read()

cards = {}
for a, b in card_blocks(y):
    blk = y[a:b]
    m = re.search(r'\.\./product/(p\d+)\.html', blk)
    if m and m.group(1) in IDS:
        cards[m.group(1)] = blk
assert set(cards) == set(IDS), sorted(cards)

ym = ld_target(y)
ybody = ym.group(1)
yblocks = product_blocks(ybody)
entries = {}
for a, b in yblocks:
    raw = ybody[a:b]
    m = re.search(r'product/(p\d+)\.html', raw)
    if m and m.group(1) in IDS:
        entries[m.group(1)] = raw
assert set(entries) == set(IDS), sorted(entries)

# ---------- 2. remove from yard ----------
for pid in IDS:
    blk = cards[pid]
    assert y.count(blk) == 1, ('card', pid)
    y = y.replace(blk, '', 1)
    raw = entries[pid]
    assert ybody.count(raw) == 1, ('entry', pid)
    # include trailing comma
    pos = ybody.find(raw)
    assert ybody[pos + len(raw)] == ',', repr(ybody[pos + len(raw):pos + len(raw) + 3])
    ybody = ybody[:pos] + ybody[pos + len(raw) + 1:]

assert '"numberOfItems": 14' in y
y = y.replace('"numberOfItems": 14', '"numberOfItems": 9', 1)
y = y[:ym.start(1)] + ybody + y[ym.end(1):]
assert all(('product/%s.html' % p) not in y for p in IDS)
open(YARD, 'w', encoding='utf-8', newline='\n').write(y)
print('yard: removed 5 cards + 5 entries, items 14 -> 9')

# ---------- 3. insert into garden ----------
gm = ld_target(g)
gbody = gm.group(1)
gblocks = product_blocks(gbody)
last_end = gblocks[-1][1]
new_entries = ''.join(',\n' + entries[pid] for pid in IDS)
gbody = gbody[:last_end] + new_entries + gbody[last_end:]
assert '"numberOfItems": 4' in g
g = g.replace('"numberOfItems": 4', '"numberOfItems": 9', 1)
g = g[:gm.start(1)] + gbody + g[gm.end(1):]

gcards = card_blocks(g)
gcards.sort()
last_card_end = gcards[-1][1]
new_cards = ''
for pid in IDS:
    blk = cards[pid].replace(OLD_NAME, NEW_NAME)
    assert OLD_NAME not in blk
    new_cards += '\n' + blk
g = g[:last_card_end] + new_cards + g[last_card_end:]
open(GARDEN, 'w', encoding='utf-8', newline='\n').write(g)
print('garden: inserted 5 cards + 5 entries, items 4 -> 9')

# ---------- 4. products-data.js ----------
s = open(PD, encoding='utf-8').read()
for pid in IDS:
    pat = re.compile(
        r'(\{id:"%s",(?:shortName:"[^"]*",)?name:"(?:[^"\\]|\\.)*",category:)"%s",categorySlug:"%s"'
        % (pid, OLD_NAME, 'solar-yard-light'))
    s, n = pat.subn(r'\1"%s",categorySlug:"%s"' % (NEW_NAME, 'solar-garden-light'), s)
    assert n == 1, (pid, n)
open(PD, 'w', encoding='utf-8', newline='\n').write(s)
print('data: 5 products reclassified')

# ---------- 5. product pages: JSON-LD category, breadcrumb, hero ----------
for pid in IDS:
    f = 'product/%s.html' % pid
    t = open(f, encoding='utf-8').read()
    a = '"category": "%s",' % OLD_NAME
    assert t.count(a) == 1, (pid, 'ld category')
    t = t.replace(a, '"category": "%s",' % NEW_NAME)
    b = re.compile(r'("name": ")%s(",\s*\n\s*"item": "https://minglulighting\.com/category/)solar-yard-light(\.html")' % re.escape(OLD_NAME))
    t, n = b.subn(r'\1' + NEW_NAME + r'\2solar-garden-light\3', t)
    assert n == 1, (pid, 'breadcrumb', n)
    c = '<p>%s - Professional grade' % OLD_NAME
    assert t.count(c) == 1, (pid, 'hero')
    t = t.replace(c, '<p>%s - Professional grade' % NEW_NAME)
    open(f, 'w', encoding='utf-8', newline='\n').write(t)
print('product pages: 5 pages updated')

# ---------- 6. related-product static cards badge ----------
n_badge = 0
for f in glob.glob('product/*.html'):
    t = open(f, encoding='utf-8').read()
    orig = t
    for a, b in card_blocks(t):
        blk = t[a:b]
        if not any(re.search(r'href="(?:[^"/]*/)?%s\.html" class="product-card-(?:link|img)"' % pid, blk) for pid in IDS):
            continue
        blk2 = blk.replace('<p>%s</p>' % OLD_NAME, '<p>%s</p>' % NEW_NAME)
        if blk2 != blk:
            t = t[:a] + blk2 + t[b:]
            n_badge += 1
    if t != orig:
        open(f, 'w', encoding='utf-8', newline='\n').write(t)
print('related cards badge updated:', n_badge)

# ---------- 7. sitemap lastmod ----------
p = 'sitemap.xml'
s = open(p, encoding='utf-8').read()
for slug in ['solar-yard-light', 'solar-garden-light']:
    m = '    <loc>https://minglulighting.com/category/%s.html</loc>\n    <lastmod>' % slug
    i = s.find(m)
    assert i > 0, slug
    j = s.find('</lastmod>', i)
    s = s[:i + len(m)] + '2026-12-04' + s[j:]
open(p, 'w', encoding='utf-8', newline='\n').write(s)
import xml.dom.minidom
xml.dom.minidom.parseString(s)
print('sitemap: 2 lastmod updated')
