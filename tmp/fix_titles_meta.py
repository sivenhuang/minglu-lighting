import re, glob, html

APPLY = '--apply' in __import__('sys').argv


def shorten_title(t, fname):
    t = html.unescape(t).strip()
    # normalize brand suffix
    t = re.sub(r'\s*[|—–-]\s*Minglu Lighting\s*$', '', t).strip()
    # remove redundant year tokens at end or before colon
    t = re.sub(r'\s*[-:,]?\s*2026\s*$', '', t).strip()
    t = re.sub(r'\bComplete Buyer\'s Guide\b', "Buyer's Guide", t, flags=re.I)
    t = re.sub(r'\bComplete\s+', '', t, flags=re.I)
    t = re.sub(r'\bGuide:\s*', '', t)
    t = re.sub(r'\s+in \d{4}\s*$', '', t)
    t = re.sub(r'\s+and Beyond\s*$', '', t, flags=re.I)
    t = re.sub(r'\s*:\s*', ': ', t)
    # if still long, cut at colon or comma, keep first clause
    if len(t) + len(' | Minglu Lighting') > 60:
        if ':' in t:
            head = t.split(':')[0].strip()
            if len(head) > 10:
                t = head
        elif ',' in t:
            head = t.split(',')[0].strip()
            if len(head) > 10:
                t = head
    t = re.sub(r'\s+', ' ', t).strip(' -:,')
    # hard trim at word boundary
    brand = ' | Minglu Lighting'
    if len(t) + len(brand) > 60:
        t = t[:60 - len(brand)]
        t = t.rsplit(' ', 1)[0] if ' ' in t else t
    return t + brand


def shorten_meta(d):
    d = html.unescape(d).strip()
    d = re.sub(r'\s+', ' ', d)
    if len(d) <= 160:
        return d
    cut = d[:160]
    # prefer sentence/word boundary
    for sep in ['. ', '; ', ', ', ' ']:
        i = cut.rfind(sep)
        if i > 120:
            cut = cut[:i + (1 if sep == '.' else 0)]
            break
    cut = cut.rstrip(' ,;:-')
    if not cut.endswith('.'):
        cut += '.'
    return cut


files = [f.replace('\\', '/') for f in glob.glob('**/*.html', recursive=True)
         if not f.replace('\\', '/').startswith(('tmp/', 'output/', '.git/', 'marketing/'))]

changed = 0
for f in files:
    s = open(f, encoding='utf-8', errors='ignore').read()
    o = s
    m = re.search(r'<title>(.*?)</title>', s, re.S)
    if m and len(html.unescape(m.group(1))) > 60:
        new = shorten_title(m.group(1), f)
        s = s[:m.start(1)] + html.escape(new, quote=False) + s[m.end(1):]
    m = re.search(r'<meta name="description" content="([^"]*)"', s)
    if m and len(html.unescape(m.group(1))) > 165:
        new = shorten_meta(m.group(1))
        s = s[:m.start(1)] + html.escape(new, quote=True) + s[m.end(1):]
    if s != o:
        if APPLY:
            open(f, 'w', encoding='utf-8', newline='\n').write(s)
        changed += 1
        mt = re.search(r'<title>(.*?)</title>', s, re.S)
        mm = re.search(r'<meta name="description" content="([^"]*)"', s)
        print(f, '| title', len(html.unescape(mt.group(1))) if mt else '-', '| meta', len(html.unescape(mm.group(1))) if mm else '-')
        if mt:
            print('   T:', html.unescape(mt.group(1)))

print('changed:', changed, 'APPLY' if APPLY else 'DRY RUN')
