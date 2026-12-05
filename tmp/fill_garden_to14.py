import re, json, html
from urllib.parse import quote

F = 'category/solar-garden-light.html'
NEW_NAME = 'Solar Garden/Lawn Lights'
MISSING = ['p77', 'p79', 'p80', 'p82', 'p84']

s = open(F, encoding='utf-8').read()
js = open('assets/js/products-data.js', encoding='utf-8').read()

# ---- load product fields from data ----
products = {}
for m in re.finditer(r'\{id:"(p\d+)",(?:shortName:"[^"]*",)?name:"([^"]*)",category:"[^"]*",categorySlug:"[^"]*",description:"((?:[^"\\]|\\.)*)",image:"([^"]*)"', js):
    pid, name, desc, img = m.groups()
    products[pid] = (name, json.loads('"' + desc + '"'), img)
assert set(MISSING) <= set(products), set(MISSING) - set(products)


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
        out.append((start, nxt if nxt > 0 else find_div_close(s, start)))
    return out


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
        blocks.append((start, end))
        idx = end
    return blocks


# ---- verify missing are indeed absent ----
for pid in MISSING:
    assert 'product/%s.html' % pid not in s, pid

# ---- 1. JSON-LD entries (offsets valid now) ----
gm = ld_target(s)
body = gm.group(1)
blocks = product_blocks(body)
last = blocks[-1][1]
sample = body[blocks[-1][0]:last]


def make_entry(pid):
    name, desc, img = products[pid]
    e = sample
    e = e.replace(re.search(r'"name": "([^"]*)",', e).group(1), name, 1)
    e = re.sub(r'"description": "(?:[^"\\]|\\.)*"', '"description": ' + json.dumps(desc, ensure_ascii=False), e, count=1)
    e = re.sub(r'"image": "[^"]*"', '"image": ' + json.dumps(img.replace('assets/images/', 'assets/images/'), ensure_ascii=False), e, count=1)
    e = re.sub(r'product/p\d+\.html', 'product/%s.html' % pid, e)
    assert 'p78.html' not in e and pid in e
    return e


new_entries = ''.join(',\n      ' + make_entry(pid) for pid in MISSING)
body = body[:last] + new_entries + body[last:]
s = s[:gm.start(1)] + body + s[gm.end(1):]
assert '"numberOfItems": 9' in s
s = s.replace('"numberOfItems": 9', '"numberOfItems": 14', 1)

# ---- 2. cards (recompute positions after script edit) ----
cb = card_blocks(s)
insert_at = cb[-1][1]
# use p78 card as template
a, b = [(a, b) for a, b in cb if 'product/p78.html' in s[a:b]][0]
tmpl = s[a:b]


def make_card(pid):
    name, desc, img = products[pid]
    c = tmpl
    c = c.replace('product/p78.html', 'product/%s.html' % pid)
    c = re.sub(r'<img src="[^"]*"', '<img src="../%s"' % img.replace('assets/images/', 'assets/images/'), c, count=1)
    c = re.sub(r'alt="[^"]*"', 'alt=' + json.dumps(name, ensure_ascii=False), c, count=1)
    c = re.sub(r'<div class="product-card-overlay"><p>.*?</p></div>',
               '<div class="product-card-overlay"><p>%s</p></div>' % html.escape(desc, quote=False), c, count=1, flags=re.S)
    c = re.sub(r'(class="product-card-title"[^>]*>)[^<]*(</a>)',
               lambda m: m.group(1) + html.escape(name, quote=False) + m.group(2), c, count=1)
    c = re.sub(r'(need%20a%20quote%20for%3A%20)[^"]*(")',
               lambda m: m.group(1) + quote(name, safe='') + m.group(2), c, count=1)
    return c.rstrip()


new_cards = ''.join('\n                ' + make_card(pid) + '\n' for pid in MISSING)
s = s[:insert_at] + new_cards + s[insert_at:]
open(F, 'w', encoding='utf-8', newline='\n').write(s)

# ---- 3. validate ----
assert len(re.findall(r'<div\b', s)) == s.count('</div>'), 'div imbalance'
gm2 = ld_target(s)
d = json.loads(gm2.group(1))
me = d['mainEntity']
urls = [x['url'].split('/')[-1].replace('.html', '') for x in me['itemListElement']]
cards = [m.group(1) for m in re.finditer(r'<a href="\.\./product/(p\d+)\.html" class="product-card-img"', s)]
assert me['numberOfItems'] == len(urls) == len(cards) == 14, (me['numberOfItems'], len(urls), len(cards))
assert urls == cards, (urls, cards)
assert len(set(urls)) == 14
print('OK cards', len(cards), urls)
print('num', me['numberOfItems'])
for pid in MISSING:
    it = [x for x in me['itemListElement'] if pid in x['url']][0]
    print(pid, '|', it['name'], '|', it['image'], '|', it['description'][:70])
