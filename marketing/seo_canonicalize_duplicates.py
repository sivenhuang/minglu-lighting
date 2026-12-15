#!/usr/bin/env python3
"""Canonicalize the 19 duplicated product pages.

Groups follow the SEO diagnosis report. The first page in each group becomes
the canonical authority. Duplicate pages keep their images but align title,
visible copy, FAQ, structured data and canonical signals to the authority.

Usage:
  python marketing/seo_canonicalize_duplicates.py            # dry run
  python marketing/seo_canonicalize_duplicates.py --apply    # write back
"""
import json
import os
import re
import sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
BASE = 'https://minglulighting.com/'

GROUPS = [
    ('p2',  ['p8']),
    ('p77', ['p82', 'p84']),
    ('p78', ['p79', 'p80']),
    ('p86', ['p91', 'p92']),
    ('p87', ['p90']),
    ('p88', ['p89']),
    ('p93', ['p94']),
    ('p95', ['p96']),
]


def read(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        return f.read()


def write(path, text):
    with open(os.path.join(ROOT, path), 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def sub_once(pattern, repl, s, flags=0):
    new, n = re.subn(pattern, repl, s, count=1, flags=flags)
    if n != 1:
        raise ValueError('pattern not found: %s' % pattern[:60])
    return new


def get_head_block(src):
    title = re.search(r'<title>(.*?)</title>', src, re.S).group(1)
    desc = re.search(r'<meta name="description" content="([^"]*)"', src).group(1)
    return title, desc


def get_visible(src):
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', src, re.S).group(1)
    detail = re.search(r'<h2 class="product-title-detail">(.*?)</h2>', src, re.S).group(1)
    code = re.search(r'<p>([^<]* - Professional grade solar &amp; LED lighting solution)</p>', src).group(1)
    return h1, detail, code


def get_faq_html(src):
    m = re.search(r'<div class="product-faq">(.*?)<div class="faq-cta">', src, re.S)
    if not m:
        raise ValueError('visible FAQ block not found')
    return m.group(1)


def get_json_blocks(src):
    blocks = []
    for m in re.finditer(r'(<script type="application/ld\+json">)(.*?)(</script>)', src, re.S):
        blocks.append({'match': m, 'obj': json.loads(m.group(2))})
    return blocks


def json_text(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2)


def apply_canonical_signals(s, canonical_url, title, desc):
    s = sub_once(r'<title>.*?</title>', '<title>%s</title>' % title, s, re.S)
    s = sub_once(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + desc + m.group(2), s)
    s = sub_once(r'(<meta property="og:title" content=")[^"]*(")', lambda m: m.group(1) + title + m.group(2), s)
    s = sub_once(r'(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1) + desc + m.group(2), s)
    s = sub_once(r'(<meta name="twitter:title" content=")[^"]*(")', lambda m: m.group(1) + title + m.group(2), s)
    s = sub_once(r'(<meta name="twitter:description" content=")[^"]*(")', lambda m: m.group(1) + desc + m.group(2), s)
    s = sub_once(r'(<link rel="canonical" href=")[^"]*(")', lambda m: m.group(1) + canonical_url + m.group(2), s)
    s = re.sub(r'(<link rel="alternate" hreflang="(?:en|x-default)" href=")[^"]*(")',
               lambda m: m.group(1) + canonical_url + m.group(2), s)
    s = sub_once(r'(<meta property="og:url" content=")[^"]*(")', lambda m: m.group(1) + canonical_url + m.group(2), s)
    return s


def apply_visible(s, h1, detail, code, faq_html, old_detail):
    s = sub_once(r'<h1[^>]*>.*?</h1>', '<h1>%s</h1>' % h1, s, re.S)
    s = sub_once(r'<h2 class="product-title-detail">.*?</h2>',
                 '<h2 class="product-title-detail">%s</h2>' % detail, s, re.S)
    s = sub_once(r'<p>[^<]* - Professional grade solar &amp; LED lighting solution</p>',
                 '<p>%s</p>' % code, s)
    s = sub_once(r'(<div class="product-faq">).*?(<div class="faq-cta">)',
                 lambda m: m.group(1) + faq_html + m.group(2), s, re.S)
    if old_detail and old_detail != detail:
        s = s.replace(quote(old_detail), quote(detail))
        s = s.replace(old_detail, detail)
    return s


def apply_jsonld(s, src_blocks, canonical_url):
    blocks = get_json_blocks(s)
    src_by_type = {b['obj'].get('@type'): b for b in src_blocks}
    out = []
    for b in blocks:
        typ = b['obj'].get('@type')
        if typ == 'Product' and 'Product' in src_by_type:
            obj = b['obj']
            src = src_by_type['Product']['obj']
            obj['name'] = src['name']
            obj['description'] = src['description']
            obj['category'] = src['category']
            obj['url'] = canonical_url
            if isinstance(obj.get('offers'), dict):
                obj['offers']['url'] = canonical_url
            text = json_text(obj)
        elif typ in ('BreadcrumbList', 'FAQPage') and typ in src_by_type:
            text = json_text(src_by_type[typ]['obj'])
        else:
            text = b['match'].group(2)
        out.append(text)
    it = iter(out)
    return re.sub(r'(<script type="application/ld\+json">).*?(</script>)',
                  lambda m: m.group(1) + next(it) + m.group(2), s, flags=re.S)


def canonicalize_page(canonical_pid, dup_pid):
    canonical_url = BASE + 'product/%s.html' % canonical_pid
    src = read('product/%s.html' % canonical_pid)
    dst = read('product/%s.html' % dup_pid)

    title, desc = get_head_block(src)
    h1, detail, code = get_visible(src)
    faq_html = get_faq_html(src)
    src_blocks = get_json_blocks(src)
    _, old_detail, _ = get_visible(dst)

    new = apply_canonical_signals(dst, canonical_url, title, desc)
    new = apply_visible(new, h1, detail, code, faq_html, old_detail)
    new = apply_jsonld(new, src_blocks, canonical_url)

    if APPLY and new != dst:
        write('product/%s.html' % dup_pid, new)
    return dst != new


def remove_from_sitemap(dups):
    path = 'sitemap.xml'
    s = read(path)
    out = s
    removed = 0
    for pid in dups:
        url = BASE + 'product/%s.html' % pid
        pattern = r'\s*<url>\s*<loc>' + re.escape(url) + r'</loc>.*?</url>'
        out, n = re.subn(pattern, '', out, count=1, flags=re.S)
        removed += n
    if APPLY and removed:
        write(path, out)
    return removed


def main():
    changed = []
    for auth, dups in GROUPS:
        for pid in dups:
            if canonicalize_page(auth, pid):
                changed.append('%s -> %s' % (pid, auth))
    all_dups = [p for _, ps in GROUPS for p in ps]
    removed = remove_from_sitemap(all_dups)
    mode = 'APPLIED' if APPLY else 'DRY-RUN'
    print('%s: %d product pages changed, %d sitemap URLs removed' % (mode, len(changed), removed))
    for line in changed:
        print(' ', line)


if __name__ == '__main__':
    main()
