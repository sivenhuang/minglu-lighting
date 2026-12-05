import re, glob, os, json, html
from urllib.parse import unquote, urlparse
from collections import Counter

FILES = [f.replace('\\', '/') for f in glob.glob('**/*.html', recursive=True)
         if not f.replace('\\', '/').startswith(('tmp/', 'output/', '.git/', '.playwright-cli/', 'marketing/'))]

issues = {'broken_local': [], 'broken_img': [], 'no_title': [], 'no_meta_desc': [],
          'no_canonical': [], 'canonical_mismatch': [], 'no_h1': [], 'multi_h1': [],
          'json_fail': [], 'no_viewport': [], 'no_lang': [], 'img_no_alt': [],
          'meta_desc_long': [], 'title_long': []}

for f in FILES:
    s = open(f, encoding='utf-8', errors='ignore').read()
    base = os.path.dirname(f)

    # local html links
    for m in re.finditer(r'(?:href|action)="([^"]+\.html)(?:[?#][^"]*)?"', s):
        u = unquote(m.group(1))
        if u.startswith(('http://', 'https://', '//', '#')):
            continue
        p = os.path.normpath(os.path.join(base, u))
        if not os.path.exists(p):
            issues['broken_local'].append((f, m.group(1)))

    # images
    for m in re.finditer(r'(?:src|data-src)="([^"]+\.(?:webp|jpg|jpeg|png|svg))"', s, re.I):
        u = unquote(m.group(1))
        if u.startswith(('http://', 'https://', '//', 'data:')):
            continue
        p = os.path.normpath(os.path.join(base, u))
        if not os.path.exists(p):
            issues['broken_img'].append((f, m.group(1)))

    # img alt missing
    for m in re.finditer(r'<img\b[^>]*>', s):
        tag = m.group(0)
        if 'alt=' not in tag:
            issues['img_no_alt'].append((f, tag[:80]))

    t = re.search(r'<title>(.*?)</title>', s, re.S)
    if not t or not t.group(1).strip():
        issues['no_title'].append(f)
    elif len(t.group(1)) > 60:
        issues['title_long'].append((f, len(t.group(1))))

    md = re.search(r'<meta name="description" content="([^"]*)"', s)
    if not md or not md.group(1).strip():
        issues['no_meta_desc'].append(f)
    elif len(md.group(1)) > 165:
        issues['meta_desc_long'].append((f, len(md.group(1))))

    can = re.search(r'rel="canonical" href="([^"]*)"', s)
    if not can:
        issues['no_canonical'].append(f)
    else:
        expected = 'https://minglulighting.com/' + f
        if can.group(1).rstrip('/') != expected.rstrip('/'):
            issues['canonical_mismatch'].append((f, can.group(1)))

    n_h1 = len(re.findall(r'<h1\b', s))
    if n_h1 == 0:
        issues['no_h1'].append(f)
    elif n_h1 > 1:
        issues['multi_h1'].append((f, n_h1))

    for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', s):
        try:
            json.loads(m.group(1))
        except Exception as e:
            issues['json_fail'].append((f, str(e)[:60]))

    if 'name="viewport"' not in s:
        issues['no_viewport'].append(f)
    if not re.search(r'<html[^>]*lang=', s):
        issues['no_lang'].append(f)

for k, v in issues.items():
    print('\n=== %s : %d ===' % (k, len(v)))
    for x in v[:15]:
        print('  ', x)
