#!/usr/bin/env python3
"""Independent SEO audit of the static site, read fresh from disk.

Covers: meta completeness, title/description quality & duplication, H1,
canonical/hreflang, JSON-LD validity, image alt, internal links,
content depth, sitemap consistency, technical signals.
"""
import glob, os, re, json, html, collections, sys

BASE = 'https://minglulighting.com'
ROOT = glob.glob('*.html')
PROD = glob.glob('product/*.html')
CAT = glob.glob('category/*.html')
BLOG = glob.glob('blog/*.html')
LP = glob.glob('lp/*.html')
ALL = [p.replace('\\','/') for p in ROOT + PROD + CAT + BLOG + LP]

def read(p):
    return open(p, encoding='utf-8', errors='replace').read()

def strip(s):
    return re.sub(r'<[^>]+>', '', s)

def norm_url(u):
    return u.replace(BASE, '').strip('/').replace('index.html','')

findings = collections.defaultdict(list)  # sev -> [(code, page, detail)]
stats = {}

# ---- detect redirect & noindex pages ----
REDIRECTS = set()
NOINDEX = set()
for p in ALL:
    s = read(p)
    if re.search(r'http-equiv=["\']refresh', s):
        REDIRECTS.add(p)
    if re.search(r'name=["\']robots["\'][^>]*noindex', s) or re.search(r'noindex', s[:800]):
        NOINDEX.add(p)
        # canonical redirects (noindex page whose canonical points elsewhere) are not content pages
        cm = re.search(r'<link rel="canonical" href="(.*?)"', s)
        if cm and norm_url(cm.group(1)) != norm_url(p) and os.path.dirname(p)=='' :
            REDIRECTS.add(p)
CONTENT = [p for p in ALL if p not in REDIRECTS]

# ---- detect canonicalized duplicates ----
# A canonicalized duplicate intentionally points to another indexable page.
# Its title/description/H1 may match the authority page by design, so those
# checks must not flag it as an error.
CANON = {}
for p in CONTENT:
    m = re.search(r'<link rel="canonical" href="(.*?)"', read(p))
    CANON[p] = m.group(1) if m else ''

def self_key(p):
    return norm_url(p)

def canon_key(p):
    c = CANON.get(p, '')
    if c and norm_url(c) != self_key(p):
        return norm_url(c)
    return self_key(p)

KEY_TO_PAGE = {self_key(p): p for p in CONTENT}
CANONICALIZED = {
    p for p in CONTENT
    if p not in NOINDEX and canon_key(p) != self_key(p)
}

stats['pages_total'] = len(ALL)
stats['redirects'] = sorted(REDIRECTS)
stats['noindex'] = sorted(NOINDEX)
stats['canonicalized_duplicates'] = sorted(CANONICALIZED)

def flag(sev, code, page, detail=''):
    findings[sev].append((code, page, detail))

# ---- meta completeness / quality ----
titles = collections.defaultdict(list)
descs = collections.defaultdict(list)
for p in CONTENT:
    s = read(p)
    # title
    m = re.search(r'<title>(.*?)</title>', s, re.S)
    title = html.unescape(strip(m.group(1))).strip() if m else ''
    if not title:
        flag('P0', 'NO_TITLE', p)
    else:
        titles[title.lower()].append(p)
        if len(title) < 30:
            flag('P2', 'TITLE_SHORT', p, title)
        if len(title) > 65:
            flag('P1', 'TITLE_LONG', p, f'{len(title)} chars: {title}')
    # description
    m = re.search(r'<meta name="description" content="(.*?)"', s, re.S)
    desc = html.unescape(m.group(1)).strip() if m else ''
    if not desc:
        flag('P0', 'NO_DESC', p)
    else:
        descs[desc.lower()].append(p)
        if len(desc) < 70:
            flag('P2', 'DESC_SHORT', p, f'{len(desc)} chars')
        if len(desc) > 165:
            flag('P1', 'DESC_LONG', p, f'{len(desc)} chars')
    # canonical
    m = re.search(r'<link rel="canonical" href="(.*?)"', s)
    canon = m.group(1) if m else ''
    if not canon:
        flag('P1', 'NO_CANONICAL', p)
    elif p in CANONICALIZED:
        target = canon_key(p)
        tpage = KEY_TO_PAGE.get(target)
        if not tpage:
            flag('P0', 'CANONICAL_TARGET_MISSING', p, f'{canon}')
        elif tpage in CANONICALIZED:
            flag('P1', 'CANONICAL_CHAIN', p, f'{canon}')
    elif p not in NOINDEX:
        expect = BASE + '/' + p.replace('index.html','')
        if norm_url(canon) != norm_url(expect):
            flag('P1', 'CANONICAL_MISMATCH', p, f'{canon}')
    # hreflang
    if p not in NOINDEX and 'hreflang' not in s:
        flag('P2', 'NO_HREFLANG', p)
    # H1
    h1s = re.findall(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    if len(h1s) == 0:
        flag('P1', 'NO_H1', p)
    elif len(h1s) > 1:
        flag('P2', 'MULTI_H1', p, f'{len(h1s)} h1')
    # viewport
    if 'name="viewport"' not in s:
        flag('P1', 'NO_VIEWPORT', p)
    # lang
    if not re.search(r'<html[^>]+lang=', s):
        flag('P1', 'NO_LANG', p)

stats['titles_unique'] = len(titles)
stats['descs_unique'] = len(descs)
stats['canonicalized_meta_collisions'] = 0
for t, ps in titles.items():
    if len(ps) > 1:
        effective = {canon_key(p) for p in ps}
        if len(effective) == 1:
            stats['canonicalized_meta_collisions'] += 1
        else:
            flag('P1', 'DUP_TITLE', ps[0], f'{len(ps)} pages share: {t[:60]} | {ps[:4]}')
for d, ps in descs.items():
    if len(ps) > 1:
        effective = {canon_key(p) for p in ps}
        if len(effective) == 1:
            stats['canonicalized_meta_collisions'] += 1
        else:
            flag('P1', 'DUP_DESC', ps[0], f'{len(ps)} pages share desc | {ps[:4]}')

# ---- JSON-LD validity ----
ld_types = collections.Counter()
for p in CONTENT:
    s = read(p)
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
    if not blocks and p not in NOINDEX:
        flag('P1', 'NO_JSONLD', p)
    for b in blocks:
        try:
            obj = json.loads(b)
            t = obj.get('@type') if isinstance(obj, dict) else ('graph' if '@graph' in str(obj)[:200] else '?')
            if isinstance(t, list):
                t = ','.join(t)
            ld_types[t] += 1
        except Exception as e:
            flag('P0', 'BAD_JSONLD', p, str(e)[:80])
stats['jsonld_types'] = dict(ld_types)

# ---- image alt ----
img_total = 0
img_no_alt = 0
for p in CONTENT:
    s = read(p)
    imgs = re.findall(r'<img\b[^>]*>', s)
    for tag in imgs:
        img_total += 1
        if not re.search(r'\balt="[^"]+"', tag):
            img_no_alt += 1
stats['img_total'] = img_total
stats['img_no_alt'] = img_no_alt
if img_no_alt:
    flag('P1', 'IMG_MISSING_ALT', f'{img_no_alt}/{img_total}', 'images across site lack alt text')

# ---- internal links (resolve properly) ----
SITE_SET = set(norm_url(p) for p in ALL)
inbound = collections.Counter()
broken = []
for p in ALL:
    s = read(p)
    base = os.path.dirname(p)
    for m in re.finditer(r'href="([^"]+)"', s):
        href = m.group(1)
        if href.startswith(('http://','https://','//','mailto:','tel:','javascript:','#','data:')):
            continue
        part = href.split('?')[0].split('#')[0].strip()
        if not part: continue
        # resolve relative to page directory; treat leading / as root
        if part.startswith('/'):
            target = part.lstrip('/')
        else:
            target = os.path.normpath(os.path.join(base, part)).replace('\\','/')
        if target.endswith('/'):
            target += 'index.html'
        key = norm_url(target)
        if key in SITE_SET or target in [x.replace('\\','/') for x in ALL]:
            inbound[key] += 1
        elif not os.path.exists(target):
            broken.append((p, href, target))
stats['broken_internal'] = broken[:30]
stats['broken_count'] = len(broken)
if broken:
    flag('P1', 'BROKEN_INTERNAL_LINK', f'{len(broken)} links', str(broken[:5]))

# orphan pages (no inbound from other site pages) among indexable content
orphans = []
for p in CONTENT:
    if p in NOINDEX: continue
    key = norm_url(p)
    if inbound[key] == 0:
        orphans.append(p)
stats['orphans'] = orphans
if orphans:
    flag('P1', 'ORPHAN_PAGES', f'{len(orphans)} pages', str(orphans[:12]))

# ---- content depth (visible text word count, rough) ----
thin = []
for p in CONTENT:
    if p in NOINDEX: continue
    s = read(p)
    # strip script/style/head
    body = re.sub(r'<script.*?</script>', ' ', s, flags=re.S)
    body = re.sub(r'<style.*?</style>', ' ', body, flags=re.S)
    body = re.sub(r'<head.*?</head>', ' ', body, flags=re.S)
    text = strip(body)
    words = re.findall(r'\b\w+\b', text)
    wc = len(words)
    if wc < 150:
        thin.append((p, wc))
stats['thin_content'] = thin
if thin:
    flag('P1', 'THIN_CONTENT', f'{len(thin)} pages <150 words', str(thin[:10]))

# ---- sitemap consistency ----
sm = read('sitemap.xml')
locs = [html.unescape(x) for x in re.findall(r'<loc>(.*?)</loc>', sm)]
loc_keys = [norm_url(u) for u in locs]
stats['sitemap_locs'] = len(locs)
# duplicates
dup = [k for k,c in collections.Counter(loc_keys).items() if c>1]
if dup:
    flag('P0', 'SITEMAP_DUP', str(len(dup)), str(dup[:5]))
# indexable content not in sitemap
expected = set(norm_url(p) for p in CONTENT if p not in NOINDEX and p not in CANONICALIZED and os.path.basename(p) not in ('404.html','thank-you.html'))
missing = sorted(expected - set(loc_keys))
stats['sitemap_missing'] = missing
if missing:
    flag('P0', 'NOT_IN_SITEMAP', f'{len(missing)} pages', str(missing[:12]))
# sitemap urls that are redirect/noindex or file missing
extra_bad = []
for k in loc_keys:
    f = k if k.endswith('.html') else k + '.html'
    if k == '': continue
    if k in [norm_url(x) for x in NOINDEX] or k in [norm_url(x) for x in REDIRECTS]:
        extra_bad.append((k,'noindex/redirect'))
    elif not os.path.exists(f):
        extra_bad.append((k,'file missing'))
stats['sitemap_bad_entries'] = extra_bad
if extra_bad:
    flag('P1', 'SITEMAP_BAD_ENTRY', str(len(extra_bad)), str(extra_bad[:8]))

# ---- technical signals ----
preload_hero = sum(1 for p in CONTENT if 'rel="preload"' in read(p) and 'as="image"' in read(p))
lazy_img = sum(1 for p in CONTENT if 'loading="lazy"' in read(p))
blocking_font = [p for p in CONTENT if re.search(r'fonts\.googleapis\.com[^>]*rel="stylesheet"', read(p)) and 'media="print"' not in read(p)]
stats['preload_hero_pages'] = preload_hero
stats['lazy_img_pages'] = lazy_img
stats['blocking_font_pages'] = blocking_font
if blocking_font:
    flag('P2', 'BLOCKING_FONT', f'{len(blocking_font)} pages', str(blocking_font[:8]))

# output
report = {'stats': stats, 'findings': {sev: findings[sev] for sev in ['P0','P1','P2'] if findings[sev]}}
json.dump(report, open('tmp/_seo_audit.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)

print('=== SEO AUDIT SUMMARY ===')
print(f"pages={len(ALL)} content={len(CONTENT)} redirects={len(REDIRECTS)} noindex={len(NOINDEX)}")
for sev in ['P0','P1','P2']:
    print(f"{sev}: {len(findings[sev])} findings")
print()
for sev in ['P0','P1']:
    print(f'--- {sev} ---')
    for code, page, detail in findings[sev]:
        print(f'  {code:28} {page:28} {detail[:70]}')
print()
print('canonicalized duplicates:', ', '.join(stats['canonicalized_duplicates']) or 'none')
print('key stats:', json.dumps({k:v for k,v in stats.items() if k in ['sitemap_locs','sitemap_missing','canonicalized_meta_collisions','broken_count','orphans','img_no_alt','img_total','jsonld_types','blocking_font_pages']}, ensure_ascii=False)[:1200])
