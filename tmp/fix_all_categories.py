import re, json, html, glob, os
from urllib.parse import quote

D = json.load(open('tmp/all_cat_products.json', encoding='utf-8'))
ORDERS = json.load(open('tmp/designed_orders.json', encoding='utf-8'))
PD = 'assets/js/products-data.js'

# extra: solar-flood-light order mismatch -> use data order (p58 p97)
ORDERS['solar-flood-light'] = [p['id'] for p in D['solar-flood-light']]


def full_prod(pid):
    js = open(PD, encoding='utf-8').read()
    m = re.search(r'\{id:"%s",(?:shortName:"[^"]*",)?name:"([^"]*)",category:"[^"]*",categorySlug:"[^"]*",description:"((?:[^"\\]|\\.)*)",image:"([^"]*)"' % re.escape(pid), js)
    assert m, pid
    return {'id': pid, 'name': m.group(1), 'desc': json.loads('"' + m.group(2) + '"'), 'image': m.group(3)}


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


def card_blocks(s, grid=None, gclose=None):
    if grid is None:
        grid = 0
        gclose = len(s)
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


def make_card(pid, tmpl):
    p = full_prod(pid)
    c = tmpl
    # replace hrefs
    c = re.sub(r'\.\./product/[A-Za-z0-9-]+\.html', '../product/%s.html' % pid, c)
    c = re.sub(r'<img src="[^"]*"', '<img src="../%s"' % p['image'], c, count=1)
    c = re.sub(r'alt="[^"]*"', 'alt=' + json.dumps(p['name'], ensure_ascii=False), c, count=1)
    c = re.sub(r'<div class="product-card-overlay"><p>.*?</p></div>',
               '<div class="product-card-overlay"><p>%s</p></div>' % html.escape(p['desc'], quote=False), c, count=1, flags=re.S)
    c = re.sub(r'(class="product-card-title"[^>]*>)[^<]*(</a>)',
               lambda m: m.group(1) + html.escape(p['name'], quote=False) + m.group(2), c, count=1)
    c = re.sub(r'(need%20a%20quote%20for%3A%20)[^"]*(")',
               lambda m: m.group(1) + quote(p['name'], safe='') + m.group(2), c, count=1)
    return c.rstrip()


def make_entry(pid, tmpl):
    p = full_prod(pid)
    e = tmpl
    e = re.sub(r'"name": "(?:[^"\\]|\\.)*"', '"name": ' + json.dumps(p['name'], ensure_ascii=False), e, count=1)
    e = re.sub(r'"description": "(?:[^"\\]|\\.)*"', '"description": ' + json.dumps(p['desc'], ensure_ascii=False), e, count=1)
    e = re.sub(r'"image": "[^"]*"', '"image": ' + json.dumps(p['image'], ensure_ascii=False), e, count=1)
    e = re.sub(r'product/[A-Za-z0-9-]+\.html', 'product/%s.html' % pid, e)
    return e


SLUGS = list(ORDERS.keys())
for slug in SLUGS:
    target = ORDERS[slug]
    f = 'category/%s.html' % slug
    c = open(f, encoding='utf-8').read()
    if not os.path.exists(f):
        print('SKIP missing file', f)
        continue

    # ---- JSON-LD: read current entries ----
    targ_m = None
    for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', c):
        if 'mainEntity' in m.group(1):
            targ_m = m
            break
    assert targ_m, slug
    body = targ_m.group(1)
    ents = json_entries(body)
    ent_ids = [re.search(r'product/([A-Za-z0-9-]+)\.html', body[a:b]).group(1) for a, b in ents]
    missing = [pid for pid in target if pid not in ent_ids]
    extra = [pid for pid in ent_ids if pid not in target]
    print('\n===', slug, 'json entries', len(ent_ids), 'target', len(target), 'missing', missing, 'extra', extra)
    if missing:
        tmpl_e = body[ents[0][0]:ents[0][1]]
        sep = body[ents[0][1]:ents[1][0]] if len(ents) > 1 else ',\n      '
        new_e = sep.join(make_entry(p, tmpl_e) for p in missing)
        arr_close = body.find(']', ents[-1][1])
        body = body[:ents[-1][1]] + sep + new_e + body[arr_close:]
        c = c[:targ_m.start(1)] + body + c[targ_m.end(1):]
        # re-locate after edit
        targ_m = [m for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', c) if 'mainEntity' in m.group(1)][0]
        body = targ_m.group(1)
        ents = json_entries(body)
    if extra:
        # remove extra entries (shouldn't happen with full-repair; but handle)
        for a, b in sorted([ents[ent_ids.index(p)] for p in extra], reverse=True):
            # include leading separator
            body = body[:a] + body[b:]
        c = c[:targ_m.start(1)] + body + c[targ_m.end(1):]
        targ_m = [m for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', c) if 'mainEntity' in m.group(1)][0]
        body = targ_m.group(1)
        ents = json_entries(body)

    # reorder JSON-LD entries
    ents = json_entries(body)
    ent_ids = [re.search(r'product/([A-Za-z0-9-]+)\.html', body[a:b]).group(1) for a, b in ents]
    assert set(ent_ids) == set(target), (slug, set(ent_ids) ^ set(target))
    by_id = {pid: body[a:b] for pid, (a, b) in zip(ent_ids, ents)}
    sep = body[ents[0][1]:ents[1][0]] if len(ents) > 1 else ',\n      '
    arr_close = body.find(']', ents[-1][1])
    new_body = body[:ents[0][0]] + sep.join(by_id[p] for p in target) + body[arr_close:]
    c = c[:targ_m.start(1)] + new_body + c[targ_m.end(1):]
    # update numberOfItems
    c = re.sub(r'"numberOfItems": \d+', '"numberOfItems": %d' % len(target), c, count=1)

    # ---- cards ----
    grid = c.find('<div class="category-grid"')
    assert grid > 0, slug
    gclose = find_div_close(c, grid)
    cbs = card_blocks(c, grid, gclose)
    card_ids = [re.search(r'\.\./product/([A-Za-z0-9-]+)\.html', c[a:b]).group(1) for a, b in cbs]
    missing_c = [p for p in target if p not in card_ids]
    extra_c = [p for p in card_ids if p not in target]
    print('   cards', len(card_ids), 'missing', missing_c, 'extra', extra_c)
    if missing_c:
        tmpl_c = c[cbs[0][0]:cbs[0][1]]
        sep_c = c[cbs[0][1]:cbs[1][0]] if len(cbs) > 1 else '\n                '
        new_c = sep_c.join(make_card(p, tmpl_c) for p in missing_c)
        c = c[:cbs[-1][1]] + sep_c + new_c + c[cbs[-1][1]:]
        grid = c.find('<div class="category-grid"')
        gclose = find_div_close(c, grid)
        cbs = card_blocks(c, grid, gclose)
    if extra_c:
        for a, b in sorted([cbs[card_ids.index(p)] for p in extra_c], reverse=True):
            c = c[:a] + c[b:]
        grid = c.find('<div class="category-grid"')
        gclose = find_div_close(c, grid)
        cbs = card_blocks(c, grid, gclose)
    cbs = card_blocks(c, grid, gclose)
    card_ids = [re.search(r'\.\./product/([A-Za-z0-9-]+)\.html', c[a:b]).group(1) for a, b in cbs]
    assert set(card_ids) == set(target), (slug, set(card_ids) ^ set(target))
    by_id_c = {pid: c[a:b] for pid, (a, b) in zip(card_ids, cbs)}
    sep_c = c[cbs[0][1]:cbs[1][0]] if len(cbs) > 1 else '\n                '
    new_cards = sep_c.join(by_id_c[p] for p in target)
    c = c[:cbs[0][0]] + new_cards + c[cbs[-1][1]:]

    # validate
    assert len(re.findall(r'<div\b', c)) == c.count('</div>'), (slug, 'div')
    d = None
    for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', c):
        j = json.loads(m.group(1))
        if j.get('mainEntity'):
            d = j
    json_ids = [x['url'].split('/')[-1].replace('.html', '') for x in d['mainEntity']['itemListElement']]
    final_cards = [m.group(1) for m in re.finditer(r'<a href="\.\./product/([A-Za-z0-9-]+)\.html" class="product-card-img"', c)]
    assert json_ids == target, (slug, 'json', json_ids)
    assert final_cards == target, (slug, 'card', final_cards)
    assert d['mainEntity']['numberOfItems'] == len(target)
    print('   OK ->', ' '.join(target))
    open(f, 'w', encoding='utf-8', newline='\n').write(c)
print('\nDONE')
